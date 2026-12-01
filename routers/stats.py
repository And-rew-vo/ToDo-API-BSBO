from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import Date, and_, case, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session
from models import Task, User
from dependencies import get_current_user, task_scope
from schemas import DeadlineStats, TimingStatsResponse

router = APIRouter(prefix="/stats", tags=["statistics"])


@router.get("/", response_model=dict)
async def get_tasks_stats(db: AsyncSession = Depends(get_async_session), current_user: User = Depends(get_current_user)):
    statement = select(
        func.count(Task.id).label("total"),
        *(func.count(case((Task.quadrant == q, 1))).label(q) for q in ["Q1", "Q2", "Q3", "Q4"]),
        func.count(case((Task.completed.is_(True), 1))).label("completed"),
        func.count(case((Task.completed.is_(False), 1))).label("pending"),
    )
    row = (await db.execute(statement.where(task_scope(current_user)))).mappings().one()
    return {
        "total_tasks": row["total"],
        "by_quadrant": {q: row[q] for q in ["Q1", "Q2", "Q3", "Q4"]},
        "by_status": {s: row[s] for s in ["completed", "pending"]},
    }


@router.get("/deadlines", response_model=list[DeadlineStats])
async def get_deadline_stats(db: AsyncSession = Depends(get_async_session), current_user: User = Depends(get_current_user)):
    return (await db.scalars(select(Task).where(Task.completed.is_(False), task_scope(current_user)).order_by(Task.deadline_at.asc().nulls_last(), Task.id))).all()


@router.get("/timing", response_model=TimingStatsResponse)
async def get_timing_stats(db: AsyncSession = Depends(get_async_session), current_user: User = Depends(get_current_user)):
    completed_date = cast(Task.completed_at, Date)
    conditions = {
        "completed_on_time": and_(Task.completed.is_(True), completed_date <= Task.deadline_at),
        "completed_late": and_(Task.completed.is_(True), completed_date > Task.deadline_at),
        "on_plan_pending": and_(Task.completed.is_(False), Task.deadline_at >= date.today()),
        "overtime_pending": and_(Task.completed.is_(False), Task.deadline_at < date.today()),
    }
    statement = select(*(func.count(case((condition, 1))).label(name) for name, condition in conditions.items()))
    return (await db.execute(statement.where(task_scope(current_user)))).mappings().one()
