from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session
from models import Task
from schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"], responses={404: {"description": "Task not found"}})


@router.get("", response_model=list[TaskResponse])
async def get_all_tasks(db: AsyncSession = Depends(get_async_session)):
    return (await db.scalars(select(Task).order_by(Task.id))).all()


@router.get("/quadrant/{quadrant}", response_model=list[TaskResponse])
async def get_tasks_by_quadrant(quadrant: str, db: AsyncSession = Depends(get_async_session)):
    if quadrant not in ["Q1", "Q2", "Q3", "Q4"]:
        raise HTTPException(400, "Неверный квадрант. Используйте: Q1, Q2, Q3, Q4")
    return (await db.scalars(select(Task).where(Task.quadrant == quadrant).order_by(Task.id))).all()


@router.get("/search", response_model=list[TaskResponse])
async def search_tasks(q: str = Query(..., min_length=2), db: AsyncSession = Depends(get_async_session)):
    keyword = f"%{q.lower()}%"
    tasks = (await db.scalars(select(Task).where(or_(Task.title.ilike(keyword), Task.description.ilike(keyword))).order_by(Task.id))).all()
    if not tasks:
        raise HTTPException(404, "По данному запросу ничего не найдено")
    return tasks


@router.get("/status/{status}", response_model=list[TaskResponse])
async def get_tasks_by_status(status: str, db: AsyncSession = Depends(get_async_session)):
    if status not in ["completed", "pending"]:
        raise HTTPException(404, "Недопустимый статус. Используйте: completed или pending")
    return (await db.scalars(select(Task).where(Task.completed == (status == "completed")).order_by(Task.id))).all()


@router.get("/today", response_model=list[TaskResponse])
async def get_tasks_due_today(db: AsyncSession = Depends(get_async_session)):
    return (await db.scalars(select(Task).where(Task.deadline_at == date.today()).order_by(Task.id))).all()


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int, db: AsyncSession = Depends(get_async_session)):
    task = await db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, "Задача не найдена")
    return task


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate, db: AsyncSession = Depends(get_async_session)):
    new_task = Task(**task.model_dump(), completed=False)
    new_task._is_urgent = new_task.is_urgent
    new_task._quadrant = new_task.quadrant
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)
    return new_task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate, db: AsyncSession = Depends(get_async_session)):
    task = await get_task_by_id(task_id, db)
    update_data = task_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)
    task._is_urgent = task.is_urgent
    task._quadrant = task.quadrant
    if "completed" in update_data:
        task.completed_at = datetime.now() if task.completed else None
    await db.commit()
    await db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_200_OK)
async def delete_task(task_id: int, db: AsyncSession = Depends(get_async_session)):
    task = await get_task_by_id(task_id, db)
    deleted_task_info = {"id": task.id, "title": task.title}
    await db.delete(task)
    await db.commit()
    return {"message": "Задача успешно удалена", **deleted_task_info}


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int, db: AsyncSession = Depends(get_async_session)):
    task = await get_task_by_id(task_id, db)
    task.completed = True
    task.completed_at = datetime.now()
    await db.commit()
    await db.refresh(task)
    return task
