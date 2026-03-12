import logging
import smtplib
import os
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from dotenv import load_dotenv
from email.header import Header
from email.utils import formataddr

load_dotenv(Path(__file__).parent.parent.parent / ".env")

def email_notification(email: str, result: bool) -> bool:
    """
    发送邮件通知
    
    Args:
        to_email: 收件人邮箱
        result: 打卡结果
        
    Returns:
        bool: 发送是否成功
    """
    # 从环境变量获取 SMTP 配置
    smtp_server = os.getenv("SMTP_SERVER", "smtp.qq.com")
    smtp_port = int(os.getenv("SMTP_PORT", 465))
    smtp_password = os.getenv("SMTP_PASSWORD")  # 注意：通常是邮箱授权码
    smtp_email = os.getenv("SMTP_EMAIL")
    sender_name = os.getenv("SENDER_NAME")

    if not smtp_server or not smtp_email or not smtp_password:
        logging.error("邮件发送失败：未配置 SMTP_SERVER、SMTP_EMAIL 或 SMTP_PASSWORD")
        return False

    # 构建邮件对象
    msg = MIMEMultipart()
    msg['From'] = formataddr((Header(sender_name, 'utf-8').encode(), smtp_email))
    msg["To"] = email
        # 准备模板变量
    status_text = "成功" if result else "失败"
    color = "#67C23A" if result else "#F56C6C"  # 成功绿 / 失败红
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    msg["Subject"] = f"【打卡通知】任务执行{status_text}"

    # HTML 邮件正文
    html_content = f"""
<div style="font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; max-width: 600px; margin: 0 auto; border: 1px solid #e0e0e0; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);">
        <div style="background-color: #409EFF; padding: 20px; text-align: center;">
            <h1 style="color: #ffffff; margin: 0; font-size: 22px; font-weight: 500;">打卡结果通知</h1>
        </div>    
<div style="font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; max-width: 600px; margin: 0 auto; border: 1px solid #e0e0e0; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);">
        <div style="background-color: {color}; padding: 20px; text-align: center;">
            <h1 style="color: #ffffff; margin: 0; font-size: 22px; font-weight: 500;">打卡{status_text}通知</h1>
        </div>
        <div style="padding: 30px; background-color: #ffffff;">
            <p style="font-size: 16px; color: #333333; line-height: 1.6; margin-bottom: 20px;">您好，</p>
            <p style="font-size: 16px; color: #333333; line-height: 1.6; margin-bottom: 20px;">
                您的自动打卡任务已执行完毕，结果为：<strong style="color: green;">{status_text}</strong>。
            </p>
            <div style="padding: 15px; background-color: #f8f9fa; border-radius: 4px; border-left: 4px solid {color};">
                <p style="margin: 0; color: #606266; font-size: 14px; line-height: 1.8;">
                    <strong>执行时间：</strong>{current_time}<br>
                    <strong>任务状态：</strong>{status_text}
                </p>
            </div>
        </div>
        <div style="background-color: #f5f7fa; padding: 15px; text-align: center; border-top: 1px solid #ebeef5;">
            <p style="margin: 0; font-size: 12px; color: #909399;">此邮件由自动打卡系统发送，请勿直接回复。</p>
        </div>
    </div>
    """
    msg.attach(MIMEText(html_content, "html", "utf-8"))

    try:
        # 连接 SMTP 服务器并发送邮件
        with smtplib.SMTP_SSL(smtp_server, smtp_port) as server:
            server.login(smtp_email, smtp_password)
            server.send_message(msg)
        logging.info(f"邮件通知发送成功给 {email}")
        return True
    except Exception as e:
        logging.error(f"邮件通知发送失败给 {email}: {e}")
        return False