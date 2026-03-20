"""Схемы Pydantic для чатов."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class ChatBase(BaseModel):
    """Базовая схема чата."""
    title: str = Field(..., min_length=1, max_length=255, description="Заголовок чата")


class ChatCreate(ChatBase):
    """Схема для создания чата."""
    pass


class ChatUpdate(BaseModel):
    """Схема для обновления чата."""
    title: str | None = Field(None, min_length=1, max_length=255, description="Новый заголовок чата")


class ChatResponse(ChatBase):
    """Ответ с данными чата."""
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChatListResponse(BaseModel):
    """Ответ со списком чатов."""
    chats: list[ChatResponse]
    total: int
