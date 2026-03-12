import os
import logging
from datetime import datetime, timezone
from pathlib import Path
from decimal import Decimal

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from zoneinfo import ZoneInfo

from backend.db.session import get_db
from backend.models.task import Task
from backend.models.user import User
from backend.services.scheduler_service import scheduler, task_job, update_tasks_job
from backend.services.security_service import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
logger = logging.getLogger(__name__)
load_dotenv(Path(__file__).parent.parent.parent / ".env")

# JWT 签名密钥（生产环境务必设置成随机强密码）
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-in-production")

router = APIRouter(prefix="/user", tags=["User"])


class TaskConfigUpdatePayload(BaseModel):
    input_text: str | None = None
    cron_schedule: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class TaskActivePayload(BaseModel):
    is_active: bool


class ProfileUpdatePayload(BaseModel):
    nickname: str


def _parse_current_user_id(token: str) -> int:
    payload = decode_access_token(token)
    if payload["exp"] < int(datetime.now(timezone.utc).timestamp()):
        raise HTTPException(status_code=401, detail="访问令牌已过期")
    return int(payload["sub"])


@router.get("/home")
async def home(token: str = Depends(oauth2_scheme)):
    user_id = _parse_current_user_id(token)

    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        task = user.task
        if not task:
            return None

        current_date = datetime.now(ZoneInfo("Asia/Shanghai")).date()
        is_punched_today = False
        if task.last_checkin_time:
            last_punch_date = task.last_checkin_time.date()
            is_punched_today = current_date == last_punch_date

        if not task.cron_schedule:
            checkin_time = os.getenv("DEFAULT_CHECK_TIME")
        else:
            checkin_time = task.cron_schedule

        return {
            "checkin_time": checkin_time,
            "is_active": task.is_active,
            "cookie_enable": task.cookie_enable,
            "last_checkin_time": task.last_checkin_time,
            "last_checkin_result": task.last_checkin_result,
            "is_punched_today": is_punched_today,
        }


@router.get("/checktask")
async def checktask(token: str = Depends(oauth2_scheme)):
    user_id = _parse_current_user_id(token)

    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        task_id = user.task.id if user.task else None

    if task_id is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": 1001,
                "message": "任务不存在，请先配置任务",
            },
        )

    await task_job(task_id)
    return {"message": "任务执行已触发", "task_id": task_id}


@router.get("/task-config")
async def get_task_config(token: str = Depends(oauth2_scheme)):
    user_id = _parse_current_user_id(token)

    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        task = user.task
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在，请先配置任务")

        return {
            "input_text": task.input_text,
            "cron_schedule": task.cron_schedule,
            "latitude": float(task.latitude) if task.latitude is not None else None,
            "longitude": float(task.longitude) if task.longitude is not None else None,
            "is_active": task.is_active,
            "cookie_enable": task.cookie_enable,
        }


@router.patch("/task-config")
async def patch_task_config(
    data: TaskConfigUpdatePayload,
    token: str = Depends(oauth2_scheme),
):
    user_id = _parse_current_user_id(token)

    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        task = user.task
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在，请先配置任务")

        changed = False

        if data.input_text is not None:
            task.input_text = data.input_text
            changed = True
        if data.cron_schedule is not None:
            task.cron_schedule = data.cron_schedule
            changed = True
        if data.latitude is not None:
            task.latitude = Decimal(str(data.latitude))
            changed = True
        if data.longitude is not None:
            task.longitude = Decimal(str(data.longitude))
            changed = True

        if changed:
            db.add(task)
            db.commit()
            db.refresh(task)
            if task.is_active:
                update_tasks_job(task.id)

        return {
            "id": task.id,
            "input_text": task.input_text,
            "cron_schedule": task.cron_schedule,
            "latitude": float(task.latitude) if task.latitude is not None else None,
            "longitude": float(task.longitude) if task.longitude is not None else None,
            "is_active": task.is_active,
        }


@router.patch("/task-active")
async def patch_task_active(
    data: TaskActivePayload,
    token: str = Depends(oauth2_scheme),
):
    user_id = _parse_current_user_id(token)

    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        task = user.task
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在，请先配置任务")

        task.is_active = data.is_active
        db.add(task)
        db.commit()
        db.refresh(task)

        if task.is_active:
            update_tasks_job(task.id)
        else:
            job_id = str(task.id)
            if scheduler.get_job(job_id):
                scheduler.remove_job(job_id)

        return {
            "id": task.id,
            "is_active": task.is_active,
            "message": "任务状态已更新",
        }


@router.get("/profile")
async def get_profile(token: str = Depends(oauth2_scheme)):
    user_id = _parse_current_user_id(token)
    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        return {
            "nickname": user.nickname,
            "email": user.email,
            "is_verified": user.is_verified,
            "created_at": user.created_at,
        }


@router.patch("/profile")
async def patch_profile(
    data: ProfileUpdatePayload,
    token: str = Depends(oauth2_scheme),
):
    user_id = _parse_current_user_id(token)
    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        user.nickname = data.nickname
        db.add(user)
        db.commit()
        db.refresh(user)

        return {
            "nickname": user.nickname,
            "email": user.email,
            "is_verified": user.is_verified,
            "created_at": user.created_at,
        }
        