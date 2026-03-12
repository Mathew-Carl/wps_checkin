import os
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from dotenv import load_dotenv
import redis
import random
from backend.db.session import get_db
from backend.models.task import Task
from backend.models.user import User
from email.header import Header
from email.utils import formataddr

# 加载环境变量
load_dotenv(Path(__file__).parent.parent.parent / ".env")

logger = logging.getLogger(__name__)

def login_service(email: str, password: str) -> User:
    with get_db() as db:
        user = db.query(User).filter(User.email == email).first()
        if user and user.password == password:  # 注意：实际项目中应使用密码哈希比较
            logger.info(f"用户 {email} 登录成功")
            return user
        else:
            logger.info(f"用户 {email} 登录失败：无效的邮箱或密码")
            return None

def register_service(email: str, password: str, code: str) -> User:
    with get_db() as db:
        try:
            if not verify_code(email, code):
                logger.warning(f"用户 {email} 使用了无效的验证码")
                return None

            # 1) 创建用户
            user = User(email=email, password=password)
            db.add(user)

            # 2) 先 flush 拿到 user.id（不提交事务）
            db.flush()

            # 3) 初始化该用户的默认打卡任务配置（与用户创建同一事务）
            task = Task(user_id=user.id)
            db.add(task)

            # 4) 统一提交，任一步失败则整体回滚
            db.commit()
            db.refresh(user)
            logger.info(f"用户 {email} 注册成功，并已初始化默认任务")
            return user
        except Exception as e:
            logger.error(f"用户 {email} 注册失败: {e}")
            db.rollback()
            return None

def send_email_verification(email: str) -> int:
    """
    发送邮箱验证码
    
    Args:
        email: 收件人邮箱
        code: 验证码内容
        
    Returns:
        bool: 发送是否成功
    """
    # 从环境变量获取配置
    smtp_server = os.getenv("SMTP_SERVER", "smtp.qq.com")
    smtp_port = int(os.getenv("SMTP_PORT", 465))
    smtp_password = os.getenv("SMTP_PASSWORD")  # 注意：通常是邮箱授权码
    smtp_email = os.getenv("SMTP_EMAIL")
    sender_name = os.getenv("SENDER_NAME")
    
    # 生成验证码 (有效期 10 分钟，与邮件正文保持一致)
    code = generate_verify_code(email, 1)
    if not code:
        logger.error("验证码生成失败(Redis异常)，取消发送邮件")
        return None

    if not smtp_email or not smtp_password:
        logger.error("邮件发送失败：未配置 SMTP_EMAIL 或 SMTP_PASSWORD")
        return None

    # 构建邮件对象
    msg = MIMEMultipart()
    msg['From'] = formataddr((Header(sender_name, 'utf-8').encode(), smtp_email))
    msg['To'] = email
    msg['Subject'] = "【验证码】您的注册验证码"

    # 邮件正文 (HTML)
    html_content = f"""
    <div style="font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; max-width: 600px; margin: 0 auto; border: 1px solid #e0e0e0; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);">
        <div style="background-color: #409EFF; padding: 20px; text-align: center;">
            <h1 style="color: #ffffff; margin: 0; font-size: 22px; font-weight: 500;">邮箱验证码</h1>
        </div>
        <div style="padding: 30px; background-color: #ffffff;">
            <p style="font-size: 16px; color: #333333; line-height: 1.6; margin-bottom: 20px;">您好，</p>
            <p style="font-size: 16px; color: #333333; line-height: 1.6; margin-bottom: 20px;">
                您正在进行邮箱验证，本次验证码为：
            </p>
            <div style="text-align: center; margin: 30px 0;">
                <span style="font-size: 32px; font-weight: bold; color: #409EFF; letter-spacing: 4px; background-color: #ecf5ff; padding: 10px 20px; border-radius: 4px; border: 1px solid #d9ecff;">{code}</span>
            </div>
            <p style="font-size: 14px; color: #606266; line-height: 1.6;">
                验证码有效期为 60 秒钟，请勿泄露给他人。<br>
                如非本人操作，请忽略此邮件。
            </p>
        </div>
        <div style="background-color: #f5f7fa; padding: 15px; text-align: center; border-top: 1px solid #ebeef5;">
            <p style="margin: 0; font-size: 12px; color: #909399;">此邮件由WPS智慧打卡系统发送，请勿直接回复。</p>
        </div>
    </div>
    """
    msg.attach(MIMEText(html_content, 'html', 'utf-8'))

    try:
        # 使用 SSL 连接 (推荐)
        with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
            server.login(smtp_email, smtp_password)
            server.send_message(msg)
        logger.info(f"验证邮件已发送至: {email}")
        return code
    except Exception as e:
        logger.error(f"发送邮件异常: {e}")
        return None

def verify_code(email: str, code: str) -> bool:
    try:
        r = get_redis_client()
        key = f"verify_code:{email}"
        stored_code = r.get(key)
        if stored_code and stored_code == str(code):
            r.delete(key)  # 验证成功后删除验证码，防止重复使用
            return True
        else:
            return False
    except Exception as e:
        logger.error(f"Redis 操作失败: {e}")
        return False

def get_redis_client():
    """获取 Redis 连接"""
    return redis.Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", 6379)),
        password=os.getenv("REDIS_PASSWORD", None),
        db=int(os.getenv("REDIS_DB", 0)),
        decode_responses=True  # 自动将字节解码为字符串
    )

def generate_verify_code(email: str, expire_minutes: int = 1) -> int:
    """生成随机验证码"""
    """
    将验证码存储到 Redis，并设置过期时间
    """
    try:
        r = get_redis_client()
        # key 格式建议: verify_code:邮箱地址
        key = f"verify_code:{email}"
        # ex 参数设置过期时间（秒）
        # 生成 6 位随机验证码
        code = random.randint(100000, 999999)
        r.set(key, code, ex=expire_minutes * 60)
        return code
    except Exception as e:
        logger.error(f"Redis 存储验证码失败: {e}")
        return None

    
