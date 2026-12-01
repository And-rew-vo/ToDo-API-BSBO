from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from database import engine, get_async_session, init_db
from routers import admin, auth, stats, tasks
from scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Запуск приложения... Инициализация базы данных...")
    await init_db()
    scheduler = start_scheduler()
    print("Приложение готово к работе!")
    try:
        yield
    finally:
        print("Остановка приложения...")
        scheduler.shutdown(wait=True)
        await engine.dispose()


app = FastAPI(
    title="ToDo лист API",
    description="API для управления задачами с использованием матрицы Эйзенхауэра",
    version="3.0.0",
    contact={"name": "Андрей"},
    lifespan=lifespan,
)
app.include_router(auth.router, prefix="/api/v3")
app.include_router(tasks.router, prefix="/api/v3")
app.include_router(stats.router, prefix="/api/v3")
app.include_router(admin.router, prefix="/api/v3")


@app.get("/")
async def read_root() -> dict:
    return {
        "message": "Task Manager API - Управление задачами по матрице Эйзенхауэра",
        "version": "3.0.0",
        "database": "PostgreSQL (Supabase)",
        "docs": "/docs",
        "redoc": "/redoc",
    }


@app.get("/health")
async def health_check(db: AsyncSession = Depends(get_async_session)) -> dict:
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "disconnected"
    return {"status": "healthy", "database": db_status}
