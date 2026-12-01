from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


from .task import Task
from .user import User, UserRole

__all__ = ["Base", "Task", "User", "UserRole"]
