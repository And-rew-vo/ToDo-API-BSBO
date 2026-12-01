from datetime import date, timedelta

from sqlalchemy import Boolean, Column, Date, DateTime, Integer, String, Text, case, and_
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.sql import func

from . import Base


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    is_important = Column(Boolean, nullable=False, default=False)
    deadline_at = Column(Date, nullable=True)
    _quadrant = Column("quadrant", String(2), nullable=False)
    completed = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=False), server_default=func.now(), nullable=False)
    completed_at = Column(DateTime(timezone=False), nullable=True)

    @hybrid_property
    def is_urgent(self):
        return self.deadline_at is not None and self.days_left <= 3

    @is_urgent.expression
    def is_urgent(cls):
        return and_(cls.deadline_at.is_not(None), cls.deadline_at <= date.today() + timedelta(days=3))

    @property
    def days_left(self):
        return (self.deadline_at - date.today()).days if self.deadline_at is not None else None

    @hybrid_property
    def quadrant(self):
        return ("Q1" if self.is_urgent else "Q2") if self.is_important else ("Q3" if self.is_urgent else "Q4")

    @quadrant.expression
    def quadrant(cls):
        return case((and_(cls.is_important, cls.is_urgent), "Q1"),
                    (cls.is_important, "Q2"), (cls.is_urgent, "Q3"), else_="Q4")

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, title='{self.title}', quadrant='{self.quadrant}')>"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "is_important": self.is_important,
            "is_urgent": self.is_urgent,
            "deadline_at": self.deadline_at,
            "days_left": self.days_left,
            "quadrant": self.quadrant,
            "completed": self.completed,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }
