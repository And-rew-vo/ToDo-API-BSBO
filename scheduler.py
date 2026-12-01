import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from database import AsyncSessionLocal
from models import Task
from utils import calculate_urgency, determine_quadrant

logger = logging.getLogger(__name__)


async def update_task_urgency():
    async with AsyncSessionLocal() as db:
        try:
            tasks = (await db.scalars(select(Task).where(Task.completed.is_(False)))).all()
            updated_count = 0
            for task in tasks:
                urgency = calculate_urgency(task.deadline_at)
                quadrant = determine_quadrant(task.is_important, urgency)
                if task._is_urgent != urgency or task._quadrant != quadrant:
                    task._is_urgent = urgency
                    task._quadrant = quadrant
                    updated_count += 1
            if updated_count:
                await db.commit()
            logger.info("Обновлено задач: %s из %s", updated_count, len(tasks))
            return updated_count
        except Exception:
            await db.rollback()
            logger.exception("Ошибка автоматического обновления срочности")
            raise


def start_scheduler():
    scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
    scheduler.add_job(
        update_task_urgency,
        trigger="cron",
        hour=9,
        minute=0,
        id="update_urgency",
        name="Обновление срочности задач",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    logger.info("Планировщик задач запущен")
    return scheduler
