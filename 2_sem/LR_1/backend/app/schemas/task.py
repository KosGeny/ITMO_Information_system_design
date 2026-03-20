"""Схемы Pydantic для задач."""

import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class TaskStatusEnum(str, Enum):
    """Статусы задачи."""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskTypeEnum(str, Enum):
    """Типы задач."""
    GENERATE_RESPONSE = "generate_response"
    PROCESS_DOCUMENT = "process_document"
    ANALYZE_TEXT = "analyze_text"


class TaskBase(BaseModel):
    """Базовая схема задачи."""
    type: TaskTypeEnum
    status: TaskStatusEnum


class TaskStatusOut(TaskBase):
    """Ответ со статусом задачи."""
    id: uuid.UUID
    message_id: uuid.UUID | None = None
    document_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime
    
    # Дополнительные поля для клиента
    result_message_id: uuid.UUID | None = Field(
        None,
        description="ID сообщения с ответом ассистента (если задача завершена)"
    )
    error_message: str | None = Field(
        None,
        description="Сообщение об ошибке (если задача не удалась)"
    )
    
    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """Ответ со списком задач."""
    tasks: list[TaskStatusOut]
    total: int
