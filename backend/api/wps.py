import asyncio
import os
from datetime import datetime, timezone
from pathlib import Path
import logging
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

from backend.db.session import get_db
from backend.models.task import Task
from backend.models.user import User
from backend.services.security_service import decode_access_token
from backend.services.wps_auth_service import WPSAuthService
from backend.services.auth_service import get_redis_client

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
logger = logging.getLogger(__name__)
load_dotenv(Path(__file__).parent.parent.parent / ".env")

# JWT 签名密钥（生产环境务必设置成随机强密码）
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-in-production")

router = APIRouter(prefix="/wps", tags=["WPS"])

async def wait_for_wps_login(user_id: int, wps_auth: WPSAuthService):
    try:
        cookies = await wps_auth.wait_for_login(timeout=60)

        if not cookies:
            get_redis_client().set(f"{user_id}:status", "failed", ex=120)
            return

        with get_db() as db:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                get_redis_client().set(f"{user_id}:status", "failed", ex=120)
                return

            if not user.task:
                user.task = Task(user_id=user.id)

            # Task.cookies 是 JSON 字段，直接存 Python 结构即可
            user.task.cookies = cookies
            user.task.cookie_enable = True
            db.add(user)
            db.commit()
            logger.info(f"用户 {user.email} 的 WPS Cookie 已保存到数据库")

        get_redis_client().set(f"{user_id}:status", "success", ex=120)
        logger.info(f"用户 {user.email} 的 打卡状态已录入redis")
    except Exception as e:
        logger.error(f"等待 WPS 登录时发生错误: {e}")
        get_redis_client().set(f"{user_id}:status", "failed", ex=120)
    finally:
        await wps_auth.close()


@router.get("/qrcode")
async def qrcode(token: str = Depends(oauth2_scheme)):
    payload = decode_access_token(token)
    if payload["exp"] < int(datetime.now(timezone.utc).timestamp()):
        raise HTTPException(status_code=401, detail="访问令牌已过期")

    user_id = int(payload["sub"])

    running_loop = asyncio.get_running_loop()
    if os.name == "nt" and isinstance(running_loop, asyncio.SelectorEventLoop):
        raise HTTPException(
            status_code=503,
            detail="当前 Windows 事件循环与 Playwright 不兼容，请使用: uvicorn backend.main:app --reload --port 8080 --loop none",
        )

    try:
        wps_auth = WPSAuthService()
        qrcode_url = await wps_auth.start()
    except NotImplementedError as e:
        logger.error("Playwright 启动失败（事件循环不兼容）: %s", e)
        raise HTTPException(
            status_code=503,
            detail="Windows 事件循环不兼容导致 WPS 登录不可用，请使用 --loop none 启动服务",
        )
    except Exception as e:
        logger.error("生成 WPS 二维码失败: %s", e)
        raise HTTPException(status_code=500, detail="生成二维码失败，请稍后再试")
    # 初始化状态，120 秒过期
    get_redis_client().set(f"{user_id}:status", "wait", ex=120)

    # 后台任务：等待扫码成功并写入数据库
    asyncio.create_task(wait_for_wps_login(user_id=user_id, wps_auth=wps_auth))

    return {
        "message": "二维码已生成，请使用 WPS 扫码登录",
        "qrcode_url": qrcode_url,
        "wait_timeout_seconds": 120,
    }


@router.get("/check_login")
async def check_login(token: str = Depends(oauth2_scheme)):
    payload = decode_access_token(token)
    if payload["exp"] < int(datetime.now(timezone.utc).timestamp()):
        raise HTTPException(status_code=401, detail="访问令牌已过期")

    user_id = int(payload["sub"])
    logger.info(f"正在查询用户{user_id}的登录状态: {get_redis_client().get(f'{user_id}:status')}")
    status = get_redis_client().get(f"{user_id}:status")
    if not status:
        return {
            "status": "failed",
            "error": "状态已过期请重新获取",
        }

    return {
        "status": status if status in ["wait", "success", "failed"] else "failed",
        "error": None,
        "updated_at": int(datetime.now(timezone.utc).timestamp()),
    }
