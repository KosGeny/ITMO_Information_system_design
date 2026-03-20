"""Эндпоинты для управления документами."""

import uuid
import logging

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ...database import get_db
from ...models.user import User
from ...models.chat import Chat
from ...models.document import Document
from ...schemas.document import (
    DocumentShortResponse,
    DocumentResponse,
    DocumentListResponse,
    DocumentUploadResponse,
)
from ...core.document_parser import (
    extract_text_from_file,
    validate_file,
    MAX_FILE_SIZE,
    get_supported_extensions,
)
from ..endpoints.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chats/{chat_id}/documents", tags=["Documents"])


@router.post(
    "",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    chat_id: uuid.UUID,
    file: UploadFile = File(..., description="Файл для загрузки (PDF, DOCX, TXT)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentUploadResponse:
    """
    Загрузить документ в чат.
    
    - **file**: Файл в формате multipart/form-data
    - **chat_id**: ID чата для привязки документа
    
    Ограничения:
    - Максимальный размер: 10 МБ
    - Разрешённые форматы: PDF, DOCX, TXT
    
    Логика:
    1. Проверяет размер и тип файла
    2. Читает файл в память
    3. Извлекает текст с помощью соответствующего парсера
    4. Сохраняет документ в БД
    5. Возвращает информацию о документе
    
    Требуется аутентификация (access токен).
    """
    # Проверяем чат
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id, Chat.user_id == current_user.id)
        .first()
    )
    if chat is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Чат не найден",
        )
    
    # Проверяем имя файла
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Файл не имеет имени",
        )
    
    logger.info(f"Получен файл: {file.filename}")
    
    # Читаем файл в память
    try:
        file_bytes = await file.read()
    except Exception as e:
        logger.error(f"Ошибка чтения файла: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка при чтении файла",
        )
    
    # Валидируем файл
    is_valid, error_message = validate_file(file_bytes, file.filename)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_message,
        )
    
    # Извлекаем текст
    try:
        extracted_text = extract_text_from_file(file_bytes, file.filename)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except RuntimeError as e:
        logger.error(f"Ошибка парсинга файла {file.filename}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при извлечении текста: {str(e)}",
        )
    
    # Проверяем, что текст не пустой
    if not extracted_text.strip():
        logger.warning(f"Файл {file.filename} не содержит текста")
        # Не блокируем загрузку, но предупреждаем
    
    # Сохраняем документ в БД
    document = Document(
        chat_id=chat_id,
        file_name=file.filename,
        extracted_text=extracted_text,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    
    logger.info(
        f"Документ загружен: id={document.id}, "
        f"file={file.filename}, text_length={len(extracted_text)}"
    )
    
    return DocumentUploadResponse(
        id=document.id,
        chat_id=document.chat_id,
        file_name=document.file_name,
        uploaded_at=document.uploaded_at,
        text_length=len(extracted_text),
    )


@router.get("", response_model=DocumentListResponse)
async def get_documents(
    chat_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    """
    Получить список документов чата.
    
    Возвращает краткую информацию о документах (без текста).
    
    Требуется аутентификация (access токен).
    """
    # Проверяем чат
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id, Chat.user_id == current_user.id)
        .first()
    )
    if chat is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Чат не найден",
        )
    
    # Получаем документы
    documents = (
        db.query(Document)
        .filter(Document.chat_id == chat_id)
        .order_by(Document.uploaded_at.desc())
        .all()
    )
    
    return DocumentListResponse(
        documents=[DocumentShortResponse.model_validate(doc) for doc in documents],
        total=len(documents),
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    chat_id: uuid.UUID,
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """
    Получить конкретный документ по ID с полным текстом.
    
    Требуется аутентификация (access токен).
    Возвращает 404 если документ не найден или не принадлежит пользователю.
    """
    # Проверяем чат
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id, Chat.user_id == current_user.id)
        .first()
    )
    if chat is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Чат не найден",
        )
    
    # Получаем документ
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.chat_id == chat_id)
        .first()
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Документ не найден",
        )
    
    return DocumentResponse.model_validate(document)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    chat_id: uuid.UUID,
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """
    Удалить документ по ID.
    
    Требуется аутентификация (access токен).
    Возвращает 404 если документ не найден или не принадлежит пользователю.
    """
    # Проверяем чат
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id, Chat.user_id == current_user.id)
        .first()
    )
    if chat is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Чат не найден",
        )
    
    # Получаем документ
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.chat_id == chat_id)
        .first()
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Документ не найден",
        )
    
    # Удаляем документ
    db.delete(document)
    db.commit()
    
    logger.info(f"Документ удалён: id={document_id}")


@router.get("/info/supported-formats")
async def get_supported_formats() -> dict:
    """
    Получить информацию о поддерживаемых форматах файлов.
    
    Не требует аутентификации.
    """
    return {
        "supported_extensions": get_supported_extensions(),
        "max_file_size_mb": MAX_FILE_SIZE // 1024 // 1024,
    }
