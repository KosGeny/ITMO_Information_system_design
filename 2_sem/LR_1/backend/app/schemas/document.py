"""Схемы Pydantic для документов."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class DocumentBase(BaseModel):
    """Базовая схема документа."""
    file_name: str = Field(..., min_length=1, max_length=255, description="Имя файла")


class DocumentCreate(DocumentBase):
    """Схема для создания документа."""
    extracted_text: str = Field(..., min_length=1, description="Извлечённый текст")


class DocumentUpdate(BaseModel):
    """Схема для обновления документа."""
    file_name: str | None = Field(None, min_length=1, max_length=255)


class DocumentResponse(DocumentBase):
    """Ответ с данными документа."""
    id: uuid.UUID
    chat_id: uuid.UUID
    extracted_text: str
    uploaded_at: datetime
    
    class Config:
        from_attributes = True


class DocumentShortResponse(BaseModel):
    """Краткий ответ с данными документа (без текста)."""
    id: uuid.UUID
    chat_id: uuid.UUID
    file_name: str
    uploaded_at: datetime
    
    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Ответ со списком документов."""
    documents: list[DocumentShortResponse]
    total: int


class DocumentUploadResponse(DocumentShortResponse):
    """Ответ после загрузки документа."""
    text_length: int = Field(..., description="Длина извлечённого текста")
