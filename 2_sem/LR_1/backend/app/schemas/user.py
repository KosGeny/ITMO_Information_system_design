"""Схемы Pydantic для пользователей."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    """Базовая схема пользователя."""
    email: EmailStr


class UserCreate(UserBase):
    """Схема для регистрации пользователя."""
    password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="Пароль должен быть не менее 8 символов"
    )


class UserLogin(BaseModel):
    """Схема для входа пользователя."""
    email: EmailStr
    password: str


class UserResponse(UserBase):
    """Ответ с данными пользователя."""
    id: uuid.UUID
    created_at: datetime
    
    class Config:
        from_attributes = True


class UserInDB(UserResponse):
    """Пользователь в БД (с хэшем пароля)."""
    password_hash: str
