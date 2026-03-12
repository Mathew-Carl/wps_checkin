import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.db.session import get_db
from backend.models.task import Task
from backend.models.user import User
from backend.services.auth_service import login_service, register_service, send_email_verification, verify_code
from backend.services.security_service import create_access_token

# 读取项目根目录 .env（用于 ADMIN_EMAIL 等配置）
load_dotenv(Path(__file__).parent.parent.parent / ".env")

router = APIRouter(prefix="/auth", tags=["Auth"])


class LoginModel(BaseModel):
    """登录请求体"""

    email: str
    password: str


class RegisterModel(BaseModel):
    """注册请求体"""

    email: str
    password: str
    verify_code: int

class VerifyCodeRequest(BaseModel):
    email: str


@router.post("/login")
async def login(login_data: LoginModel):
    """
    登录接口

    返回给前端的关键内容：
    - access_token: 后续鉴权使用
    - user: 当前用户基础信息（含 role）
    - redirect: 前端应跳转到哪个页面
    - task: 当前用户打卡配置摘要（普通用户首页需要）
    - admin_panel: 管理员首页初始化数据（仅 admin 返回）

    说明：
    - 前后端分离项目，建议“后端返回 redirect 字段”，由前端路由跳转。
      不建议后端做 302 重定向。
    """
    # 1) 校验登录
    user = login_service(email=login_data.email, password=login_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="登录失败：无效的邮箱或密码")

    # 2) 角色判定
    #    优先信任数据库 role；若为空则回退 .env ADMIN_EMAIL 规则
    admin_email = os.getenv("ADMIN_EMAIL")
    role = user.role or ("admin" if user.email == admin_email else "user")

    if role == "admin":
        return{
            "message": "登录成功",
            "access_token": create_access_token(user_id=user.id, role=role),
            "role": "admin",
            "redirect": "/admin/dashboard",
        }
    if role == "user":
        return{
            "message": "登录成功",
            "access_token": create_access_token(user_id=user.id, role=role),
            "role": "user",
            "redirect": "/user/home",
        }



@router.post("/register")
async def register(register_data: RegisterModel):
    """注册接口：保持简单可用"""
    user = register_service(
        email=register_data.email,
        password=register_data.password,
        code=register_data.verify_code,
    )
    if not user:
        raise HTTPException(status_code=400, detail="注册失败：可能是验证码错误或邮箱已被注册")

    return{
        "message": "登录成功",
        "access_token": create_access_token(user_id=user.id, role='user'),
        "role": "user",
        "redirect": "/user/home",
    }

@router.post("/verify-code")
async def get_verify_code(request: VerifyCodeRequest):
    """获取验证码接口：保持简单可用"""
    # 这里可以添加一些限制，比如同一邮箱1分钟内只能请求一次验证码等
    success = send_email_verification(request.email)
    if not success:
        raise HTTPException(status_code=400, detail="验证码发送失败：可能是邮箱格式错误或服务器问题")
    return {"message": "验证码已发送"}
