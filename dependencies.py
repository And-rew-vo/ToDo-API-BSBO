from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import true
from sqlalchemy.ext.asyncio import AsyncSession

from auth_utils import decode_access_token
from database import get_async_session
from models import Task, User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v3/auth/login")


async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_async_session)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось проверить учетные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    subject = payload.get("sub") if payload else None
    try:
        if not isinstance(subject, str):
            raise ValueError
        user_id = int(subject)
        if user_id <= 0 or user_id > 2147483647:
            raise ValueError
    except (ValueError, TypeError):
        raise credentials_exception
    user = await db.get(User, user_id)
    if user is None:
        raise credentials_exception
    return user


async def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Недостаточно прав доступа")
    return current_user


def task_scope(current_user: User):
    return true() if current_user.role == UserRole.ADMIN else Task.user_id == current_user.id
