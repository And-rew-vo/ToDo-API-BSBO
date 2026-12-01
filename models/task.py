from datetime import date, timedelta

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text, case, and_
from sqlalchemy.orm import relationship
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.sql import func

from . import Base
from utils import calculate_days_until_deadline, calculate_urgency, determine_quadrant


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    is_important = Column(Boolean, nullable=False, default=False)
    deadline_at = Column(Date, nullable=True)
    _is_urgent = Column("is_urgent", Boolean, nullable=False, default=False)
    _quadrant = Column("quadrant", String(2), nullable=False)
    completed = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=False), server_default=func.now(), nullable=False)
    completed_at = Column(DateTime(timezone=False), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    owner = relationship("User", back_populates="tasks")

    @hybrid_property
    def is_urgent(self):
        return calculate_urgency(self.deadline_at)

    @is_urgent.expression
    def is_urgent(cls):
        return and_(cls.deadline_at.is_not(None), cls.deadline_at <= date.today() + timedelta(days=3))

    @property
    def days_left(self):
        return calculate_days_until_deadline(self.deadline_at)

    @hybrid_property
    def quadrant(self):
        return determine_quadrant(self.is_important, self.is_urgent)

    @quadrant.expression
    def quadrant(cls):
        return case((and_(cls.is_important, cls.is_urgent), "Q1"),
                    (cls.is_important, "Q2"), (cls.is_urgent, "Q3"), else_="Q4")

    @property
    def status_message(self):
        if self.completed:
            if self.deadline_at is not None and self.completed_at is not None:
                return "Задача выполнена в срок" if self.completed_at.date() <= self.deadline_at else "Задача выполнена с нарушением срока"
            return "Задача выполнена"
        if self.deadline_at is None:
            return "Дедлайн не указан"
        if self.days_left < 0:
            return "Задача просрочена"
        if self.days_left == 0:
            return "Срок выполнения истекает сегодня"
        return f"До дедлайна осталось дней: {self.days_left}"

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, title='{self.title}', quadrant='{self.quadrant}')>"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "description": self.description,
            "is_important": self.is_important,
            "is_urgent": self.is_urgent,
            "deadline_at": self.deadline_at,
            "days_left": self.days_left,
            "status_message": self.status_message,
            "quadrant": self.quadrant,
            "completed": self.completed,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }
