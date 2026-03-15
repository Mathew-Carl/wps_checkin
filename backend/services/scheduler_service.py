import logging
import asyncio
from apscheduler.triggers.cron import CronTrigger
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from .checkin_service import checkin_service, CheckinAlreadyDoneException, LoginExpiredException, CheckinFailedException
from .notification_service import email_notification as send_notification
from backend.db.session import get_db
from backend.models.task import Task
import os
from pathlib import Path
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from datetime import datetime
from zoneinfo import ZoneInfo


logger = logging.getLogger(__name__)

load_dotenv(Path(__file__).parent.parent.parent / ".env")

scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")


async def task_job(task_id: int):
    with get_db() as db:
        task = db.query(Task).get(task_id)
        # 修复：必须先检查 task 是否存在，否则 task.input_text 会报错
        if not task or not task.cookie_enable or task.is_active == False:
            logger.warning(f"任务 {task_id} 不存在或已停用，取消执行")
            return
        if not task.input_text:
            logger.warning(f"任务 {task_id} 缺少输入文本，取消执行")
            return
        input_text = task.input_text
        user_email = task.user.email 
        cookies = task.cookies
        # Decimal 转 float，防止 JSON 序列化或 Playwright 报错
        latitude = float(task.latitude) if task.latitude is not None else float(os.getenv("DEFAULT_LATITUDE", 0.0))
        longitude = float(task.longitude) if task.longitude is not None else float(os.getenv("DEFAULT_LONGITUDE", 0.0))
        
    if not cookies:
        logger.warning(f"任务 {task_id} ({input_text}) 缺少 Cookies，跳过执行")
        return

    max_retries = 3
    for attempt in range(1, max_retries + 1):
        try:
            success = await checkin_service(
                cookies=cookies,
                input_name=input_text,
                latitude=latitude,
                longitude=longitude
            )
            if success:
                logger.info(f"{input_text} 打卡成功")
                send_notification(email=user_email,result=True)
                with get_db() as db:
                    task = db.query(Task).get(task_id)
                    task.last_checkin_time = datetime.now(ZoneInfo("Asia/Shanghai"))
                    task.last_checkin_result = "打卡成功"
                    db.add(task)
                    db.commit()
                return
            else:
                logger.info(f"{input_text} 打卡失败，可能需要检查打卡流程或页面结构")
                if attempt == max_retries:
                    send_notification(email=user_email,result=False)
                    with get_db() as db:
                        task = db.query(Task).get(task_id)
                        task.last_checkin_time = datetime.now(ZoneInfo("Asia/Shanghai"))
                        task.last_checkin_result = "三次尝试后打卡未知失败"
                        db.add(task)
                        db.commit()
                    return

        except CheckinAlreadyDoneException as e:
            logger.info(f"{input_text} 已经执行过打卡了，无法继续打卡")
            with get_db() as db:
                task = db.query(Task).get(task_id)
                task.last_checkin_time = datetime.now(ZoneInfo("Asia/Shanghai"))
                task.last_checkin_result = "该时间打卡时发现已打卡"
                db.add(task)
                db.commit()
            return

        except LoginExpiredException as e:
            logger.info(f"{input_text} 登录已过期，需要重新登录")
            send_notification(email=user_email,result=False)
            with get_db() as db:
                task = db.query(Task).get(task_id)
                task.last_checkin_time = datetime.now(ZoneInfo("Asia/Shanghai"))
                task.last_checkin_result = "登录已过期,需要重新登录"
                task.cookie_enable = False
                db.add(task)
                db.commit()
            return

        except Exception as e:
            logger.error(f"{input_text} 打卡执行出错: {e}")
            if attempt == max_retries:
                send_notification(email=user_email,result=False)
                with get_db() as db:
                    task = db.query(Task).get(task_id)
                    task.last_checkin_time = datetime.now(ZoneInfo("Asia/Shanghai"))
                    task.last_checkin_result = "未知异常,打卡失败"
                    db.add(task)
                    db.commit()
                return
        logger.info(f"等待 300 秒后进行下一次重试...")
        await asyncio.sleep(300)

def fetch_all_user_tasks():
    with get_db() as db:
        # 只查询 ID，避免 Session 关闭后 ORM 对象游离导致属性访问错误
        tasks = db.query(Task.id).filter(Task.cookie_enable == True, Task.is_active == True).all()
        return [t[0] for t in tasks]
    
def update_tasks_job(task_id: int):
    input_text = ""
    cron_schedule = None
    with get_db() as db:
        task = db.query(Task).get(task_id)
        # 修复：先检查 task 是否存在，再访问属性，防止 AttributeError
        if not task or not task.cookie_enable or task.is_active == False:
            logger.warning(f"任务 {task_id} 不存在或已停用，取消执行")
            return
        input_text = task.input_text
        cron_schedule = task.cron_schedule

    # 逻辑移出 DB Session
    # 修复：使用 if not 兼容 None 和空字符串的情况，防止 split 报错
    if not cron_schedule:
        default_time = os.getenv("DEFAULT_CHECK_TIME", "18:00")
        hour, minute = map(int, default_time.split(':'))
    else:
        hour, minute = map(int, cron_schedule.split(':'))

    scheduler.add_job(
    func=task_job,
    trigger=CronTrigger(hour=hour, minute=minute, jitter=600),
    args=(task_id,),
    id=str(task_id),
    replace_existing=True
    )
    logger.info(f"更新 {input_text} 的定时任务")

@asynccontextmanager
async def schedule_life():
    scheduler.start()
    logger.info("定时任务调度器已启动")

    task_ids = fetch_all_user_tasks()
    for task_id in task_ids:
        update_tasks_job(task_id)

    yield

    logger.info("定时任务调度器正在关闭...")
    scheduler.shutdown()


    
        