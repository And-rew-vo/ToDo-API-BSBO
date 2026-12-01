from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from auth_utils import create_access_token, get_password_hash, verify_password
from database import get_async_session
from dependencies import get_current_user
from models import User, UserRole
from schemas_auth import PasswordChange, Token, UserCreate, UserResponse

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_async_session)):
    for field, value, message in [
        (User.email, user_data.email, "Пользователь с таким email уже существует"),
        (User.nickname, user_data.nickname, "Пользователь с таким никнеймом уже существует"),
    ]:
        if await db.scalar(select(User.id).where(field == value)):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, message)
    user = User(nickname=user_data.nickname, email=user_data.email,
                hashed_password=get_password_hash(user_data.password), role=UserRole.USER)
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email или никнейм уже занят")
    await db.refresh(user)
    return user


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_async_session)):
    user = await db.scalar(select(User).where(User.email == form_data.username))
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Неверный email или пароль",
                            headers={"WWW-Authenticate": "Bearer"})
    return {"access_token": create_access_token({"sub": str(user.id), "role": user.role.value}),
            "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/change-password")
async def change_password(data: PasswordChange, db: AsyncSession = Depends(get_async_session),
                          current_user: User = Depends(get_current_user)):
    if not verify_password(data.old_password, current_user.hashed_password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Неверный старый пароль")
    current_user.hashed_password = get_password_hash(data.new_password)
    await db.commit()
    return {"message": "Пароль успешно изменён"}
