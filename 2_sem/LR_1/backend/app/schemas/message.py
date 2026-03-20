"""Схемы Pydantic для сообщений."""

import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict, StringConstraints
from typing_extensions import Annotated


class MessageRole(str, Enum):
    """Роль отправителя сообщения."""
    USER = "user"
    ASSISTANT = "assistant"


class MessageStatus(str, Enum):
    """Статус сообщения."""
    PENDING = "pending"
    SENT = "sent"
    GENERATED = "generated"


class MessageBase(BaseModel):
    """Базовая схема сообщения."""
    content: Annotated[str, StringConstraints(min_length=1, max_length=50000)]


class MessageCreate(MessageBase):
    """Схема для создания сообщения."""
    document_ids: list[uuid.UUID] = Field(
        default_factory=list,
        description="Список UUID документов, прикреплённых к сообщению"
    )


class MessageResponse(MessageBase):
    """Ответ с данными сообщения."""
    id: uuid.UUID
    chat_id: uuid.UUID
    role: str
    status: str
    replied_to_id: uuid.UUID | None
    created_at: datetime
    document_ids: list[uuid.UUID] = Field(
        default_factory=list,
        description="Список UUID документов, прикреплённых к сообщению"
    )

    # Это поле не маппится из модели, а устанавливается вручную
    task_id: uuid.UUID | None = None


class MessageWithTask(MessageResponse):
    """Сообщение с информацией о задаче."""
    task_id: uuid.UUID | None
    task_status: str | None = None


class MessageListResponse(BaseModel):
    """Ответ со списком сообщений."""
    model_config = ConfigDict(from_attributes=False)
    
    messages: list[MessageResponse]
    total: int
