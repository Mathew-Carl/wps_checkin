"""
只做 Access Token 的最小安全模块（教学版）

你当前诉求：
- 只要“授予 token + 解析 token”
- 不做密码哈希相关逻辑

这个文件就保留 2 个核心函数：
1) create_access_token()  -> 登录成功后签发 token
2) decode_access_token()  -> 受保护接口里解析 token

配套约定：
- token 里最少放 `sub`(用户ID) 和 `role`(admin/user)
- 过期时间用 `exp`
"""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from jose import JWTError, jwt


# ------------------------------------------------------------
# 1) 读取 .env 配置
# ------------------------------------------------------------
# 你需要在 .env 里加：
#   SECRET_KEY=一串很长很随机的字符串
# 可选：
#   ACCESS_TOKEN_EXPIRE_MINUTES=120
load_dotenv(Path(__file__).parent.parent.parent / ".env")

# JWT 签名密钥（生产环境务必设置成随机强密码）
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-in-production")

# 签名算法（HS256 对小项目够用）
ALGORITHM = "HS256"


def create_access_token(
    user_id: int,
    role: str
) -> str:
    """
    生成 access token（登录成功后调用）。

    参数：
    - user_id: 用户 ID（会写入 sub）
    - role: 用户角色（admin/user）
    - expires_minutes: 可选自定义有效期，不传走默认值

    返回：
    - JWT 字符串
    """
    # 统一用 UTC 计算过期时间，避免时区问题
    expire_at = datetime.now(timezone.utc) + timedelta(weeks=1)

    # payload 是 token 内部数据
    payload: Dict[str, Any] = {
        "sub": str(user_id),  # 标准字段：主体（这里放用户ID）
        "role": role,         # 自定义字段：角色
        "exp": expire_at,     # 标准字段：过期时间
    }

    # 用 SECRET_KEY + ALGORITHM 签名
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token


def decode_access_token(token: str) -> Dict[str, Any]:
    """
    解析并校验 access token。

    返回：
    - 成功：payload 字典（可取 sub / role）
    - 失败：抛 ValueError（如过期、篡改、格式错误）
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError as exc:
        # 统一抛出业务可读异常，让 API 层返回 401
        raise ValueError("token 无效或已过期") from exc

