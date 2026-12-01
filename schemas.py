from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TaskBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=100, description="Название задачи")
    description: Optional[str] = Field(None, max_length=500, description="Описание задачи")
    is_important: bool = Field(..., description="Важность задачи")
    deadline_at: Optional[date] = Field(None, description="Плановый дедлайн задачи")


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=100, description="Новое название задачи")
    description: Optional[str] = Field(None, max_length=500, description="Новое описание")
    is_important: Optional[bool] = Field(None, description="Новая важность")
    deadline_at: Optional[date] = Field(None, description="Новый дедлайн")
    completed: Optional[bool] = Field(None, description="Статус выполнения")

    @field_validator("title", "is_important", "completed")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Поле можно не передавать, но оно не может быть null")
        return value


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True)

    deadline_at: Optional[date] = None
    days_left: Optional[int] = None
    is_urgent: bool
    status_message: str
    user_id: int

    id: int = Field(..., description="Уникальный идентификатор задачи", examples=[1])
    quadrant: str = Field(..., description="Квадрант матрицы Эйзенхауэра (Q1, Q2, Q3, Q4)", examples=["Q1"])
    completed: bool = Field(False, description="Статус выполнения задачи")
    created_at: datetime = Field(..., description="Дата и время создания задачи")
    completed_at: Optional[datetime] = Field(None, description="Дата и время завершения задачи")


class DeadlineStats(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str
    description: Optional[str]
    created_at: datetime
    days_left: Optional[int]


class TimingStatsResponse(BaseModel):
    completed_on_time: int = Field(..., description="Завершены в срок")
    completed_late: int = Field(..., description="Завершены с нарушением срока")
    on_plan_pending: int = Field(..., description="Невыполненные задачи в пределах срока")
    overtime_pending: int = Field(..., description="Просроченные невыполненные задачи")
