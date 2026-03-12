import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api import admin, auth, user, wps
from backend.models.base import Base
from backend.models.user import User
from backend.db.session import engine, get_db
from backend.services.scheduler_service import schedule_life


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时自动建表（开发环境方便；生产建议用 Alembic）
    Base.metadata.create_all(bind=engine)

    # 根据 .env 配置自动创建管理员
    admin_email = os.getenv("ADMIN_EMAIL")
    admin_password = os.getenv("ADMIN_PASSWORD")
    if admin_email and admin_password:
        admin_email = admin_email.strip()
        admin_password = admin_password.strip()

        with get_db() as db:
            deleted_count = (
                db.query(User)
                .filter(User.role == "admin", User.email != admin_email)
                .delete(synchronize_session=False)
            )
            if deleted_count:
                logging.getLogger(__name__).info(
                    "已删除多余管理员账户数量: %s", deleted_count
                )

            admin_user = db.query(User).filter(User.email == admin_email).first()
            if not admin_user:
                # 创建管理员，注意：根据现有逻辑密码为明文，且需确保 User 模型支持 role 字段
                admin_user = User(email=admin_email, password=admin_password, role="admin")
                db.add(admin_user)
                logging.getLogger(__name__).info(f"已初始化管理员账户: {admin_email}")
            else:
                if hasattr(admin_user, "role") and admin_user.role != "admin":
                    admin_user.role = "admin"
                if admin_user.password != admin_password:
                    admin_user.password = admin_password

            db.commit()

    # 启动/关闭 APScheduler
    async with schedule_life():
        yield


app = FastAPI(
    title="FastAPI + Vue Backend",
    version="1.0.0",
    lifespan=lifespan,
)


# 前端跨域（开发默认放开；生产请改成白名单）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 注册路由
app.include_router(auth.router)
app.include_router(user.router)
app.include_router(admin.router)
app.include_router(wps.router)


@app.get("/")
async def root():
    return {"message": "backend is running"}


@app.get("/health")
async def health():
    return {"status": "ok"}
