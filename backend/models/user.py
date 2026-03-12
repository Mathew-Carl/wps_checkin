# backend/models/user.py

from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.orm import relationship
import random

from .base import Base

def generate_chinese_nickname():
    # 1. 准备一个全是好听汉字的“抽奖箱”
    good_chars = "风雪云月星辰山川草木春夏秋冬清明浩宇静远"
    
    # 2. 随机抽取 2 个字拼在一起
    random_chars = ''.join(random.choices(good_chars, k=2))
    
    # 3. 拼接前缀
    return f"{random_chars}"  # 比如生成："清云"、"星辰"

class User(Base):
    """
    用户模型，对应数据库中的 'users' 表。
    该表用于存储系统用户的基本信息、认证凭据和通知设置。
    """
    # __tablename__ 属性告诉 SQLAlchemy 这个 Python 类应该映射到哪个数据库表。
    __tablename__ = "users"

    # id: 用户唯一标识符，主键，自增
    id = Column(Integer, primary_key=True, index=True)
    
    # nickname: 用户昵称，字符串类型，可空 (意味着用户可以不设置昵称)
    nickname = Column(String(15), nullable=True, default=lambda: generate_chinese_nickname())
    
    # email: 用户邮箱，字符串类型，唯一且不可为空，用于登录和发送验证码
    email = Column(String(255), unique=True, index=True, nullable=False)
    
    # password: 存储用户密码的哈希值，字符串类型，不可为空。
    # 永远不要直接存储明文密码！
    password = Column(String(255), nullable=False)
    
    # role: 用户角色，例如 'admin' 或 'user'，字符串类型，不可为空。
    # 默认值可以设置为 'user'
    role = Column(String(50), default="user", nullable=False)
    
    # is_verified: 邮箱是否已验证，布尔类型，不可为空。新注册用户通常为 False。
    is_verified = Column(Boolean, default=False, nullable=False)
    
    # created_at: 用户注册时间，DateTime 类型，自动设置为当前时间（上海时区）。
    # 使用 ZoneInfo("Asia/Shanghai") 确保插入时采用北京时间。
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(ZoneInfo("Asia/Shanghai")),
        nullable=False,
    )

    task = relationship(
        "Task",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        single_parent=True,
    )
    
    def __repr__(self):
        """
        一个方便的调试方法，当打印 User 对象时，会显示其 id 和 email。
        """
        return f"<User(id={self.id}, email='{self.email}', nickname='{self.nickname}')>"

