"""
数据库会话模块（给 FastAPI 路由提供数据库连接）。

你可以把这个文件理解为：
1) 先创建“数据库总连接器” engine
2) 再基于 engine 创建“会话工厂” SessionLocal
3) 最后提供 get_db() 给路由依赖注入使用
"""

import os
from typing import Generator
from contextlib import contextmanager
from dotenv import load_dotenv
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

load_dotenv(Path(__file__).parent.parent.parent / ".env")

# 数据库连接地址：优先读环境变量 DATABASE_URL
# 默认值改为 MySQL 连接串示例（请按你的账号密码和库名修改）
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:123456@127.0.0.1:3306/fastapi_vue?charset=utf8mb4",
)


# SQLite 在多线程下需要加这个参数，否则会出现线程访问限制错误
# MySQL / PostgreSQL 不需要该参数
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}


# -----------------------------
# 为什么需要 engine？
# -----------------------------
# engine 是 SQLAlchemy 与数据库之间的“底层总连接器”：
# - 负责创建与管理数据库连接池
# - 负责把 SQL 发送到数据库
# - 负责连接探活（pool_pre_ping=True）
#
# 没有 engine，Session 不知道要连哪一个数据库。
# 所以：SessionLocal 必须 bind=engine。
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # 取连接前先探活，减少“连接失效”报错
    connect_args=connect_args,
)


# SessionLocal 是“会话工厂”（注意：不是会话实例）
# 每次调用 SessionLocal() 才会得到一个新的 Session 对象
SessionLocal = sessionmaker(
    autocommit=False,  # 不自动提交，业务里自己 commit/rollback
    autoflush=False,   # 不自动 flush，避免查询时意外触发写入
    bind=engine,       # 把会话绑定到上面的 engine
)


@contextmanager
def get_db() -> Generator[Session, None, None]:
    """
    FastAPI 依赖函数：每个请求分配一个 db 会话，请求结束自动关闭。

    用法（在路由中）：
        def xxx(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()  # 1) 创建会话
    try:
        yield db         # 2) 交给路由函数使用
    finally:
        db.close()       # 3) 无论成功/异常，最终都关闭，防止连接泄漏
