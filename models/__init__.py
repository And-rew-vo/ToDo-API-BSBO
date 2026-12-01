from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


from .task import Task

__all__ = ["Base", "Task"]
