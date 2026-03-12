import os
from decimal import Decimal
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

from backend.db.session import get_db
from backend.models.task import Task
from backend.models.user import User
from backend.services.scheduler_service import scheduler, update_tasks_job
from backend.services.security_service import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

load_dotenv(Path(__file__).parent.parent.parent / ".env")

# JWT 签名密钥（生产环境务必设置成随机强密码）
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-in-production")

# 读取项目根目录 .env（用于 ADMIN_EMAIL 等配置）
load_dotenv(Path(__file__).parent.parent.parent / ".env")

router = APIRouter(prefix="/admin", tags=["Admin"])


class AdminTaskStatusPayload(BaseModel):
    is_active: bool


class AdminTaskConfigPayload(BaseModel):
    cron_schedule: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    input_text: str | None = None


def _validate_admin(token: str):
    payload = decode_access_token(token)
    if payload["role"] != "admin":
        raise HTTPException(status_code=401, detail="非法请求")
    if payload["exp"] < int(datetime.now(timezone.utc).timestamp()):
        raise HTTPException(status_code=401, detail="访问令牌已过期")


@router.get("/dashboard")
async def dashboard(token: str = Depends(oauth2_scheme)):
    _validate_admin(token)
    with get_db() as db:
        users = db.query(User).all()
        tasks = db.query(Task).all()

        enabled_task_count = sum(1 for t in tasks if t.is_active)
        cookie_ready_count = sum(1 for t in tasks if t.cookie_enable)

        return {
            "total_users": len(users),
            "total_tasks": len(tasks),
            "enabled_tasks": enabled_task_count,
            "cookie_ready_tasks": cookie_ready_count,
            "global_latitude": os.getenv("DEFAULT_LATITUDE"),
            "global_longitude": os.getenv("DEFAULT_LONGITUDE"),
            "global_checktime": os.getenv("DEFAULT_CHECK_TIME"),
        }


@router.get("/users")
async def users(token: str = Depends(oauth2_scheme)):
    _validate_admin(token)
    with get_db() as db:
        users = db.query(User).all()
        user_list = []
        for u in users:
            task = u.task
            user_list.append(
                {
                    "id": u.id,
                    "email": u.email,
                    "name": task.input_text if task else None,
                    "task": {
                        "is_active": task.is_active if task else False,
                        "cookie_enable": task.cookie_enable if task else False,
                        "cron_schedule": task.cron_schedule if task else None,
                        "last_checkin_time": task.last_checkin_time.isoformat() if (task and task.last_checkin_time) else None,
                        "last_checkin_result": task.last_checkin_result if task else None,
                    },
                }
            )
        return user_list


@router.patch("/users/{user_id}/task-status")
async def patch_user_task_status(
    user_id: int,
    data: AdminTaskStatusPayload,
    token: str = Depends(oauth2_scheme),
):
    _validate_admin(token)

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
            "user_id": user.id,
            "task_id": task.id,
            "is_active": task.is_active,
            "message": "任务状态已更新",
        }


@router.patch("/users/{user_id}/task-config")
async def patch_user_task_config(
    user_id: int,
    data: AdminTaskConfigPayload,
    token: str = Depends(oauth2_scheme),
):
    _validate_admin(token)

    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        task = user.task
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在，请先配置任务")

        changed = False

        if data.cron_schedule is not None:
            task.cron_schedule = data.cron_schedule
            changed = True
        if data.latitude is not None:
            task.latitude = Decimal(str(data.latitude))
            changed = True
        if data.longitude is not None:
            task.longitude = Decimal(str(data.longitude))
            changed = True
        if data.input_text is not None:
            task.input_text = data.input_text
            changed = True

        if changed:
            db.add(task)
            db.commit()
            db.refresh(task)
            if task.is_active:
                update_tasks_job(task.id)

        return {
            "user_id": user.id,
            "task_id": task.id,
            "cron_schedule": task.cron_schedule,
            "latitude": float(task.latitude) if task.latitude is not None else None,
            "longitude": float(task.longitude) if task.longitude is not None else None,
            "input_text": task.input_text,
            "is_active": task.is_active,
            "message": "任务配置已更新",
        }
