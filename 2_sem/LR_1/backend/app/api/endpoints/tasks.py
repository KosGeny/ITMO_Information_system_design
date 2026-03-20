"""Эндпоинты для получения статуса задач."""

import uuid
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ...database import get_db
from ...models.user import User
from ...models.chat import Chat
from ...models.task import Task, TaskStatus
from ...models.message import Message
from ...schemas.task import TaskStatusOut
from ..endpoints.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("/{task_id}", response_model=TaskStatusOut)
async def get_task_status(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskStatusOut:
    """
    Получить статус задачи по ID.
    
    Возвращает:
    - **id**: UUID задачи
    - **type**: Тип задачи (generate_response, process_document, analyze_text)
    - **status**: Текущий статус (queued, processing, completed, failed)
    - **message_id**: ID сообщения, для которого создана задача
    - **created_at**: Время создания задачи
    - **updated_at**: Время последнего обновления
    - **result_message_id**: ID сообщения с ответом ассистента (если completed)
    - **error_message**: Сообщение об ошибке (если failed)
    
    Требуется аутентификация (access токен).
    
    Задача принадлежит пользователю, если сообщение, с которым она связана,
    принадлежит чату пользователя.
    """
    # Получаем задачу
    task = db.query(Task).filter(Task.id == task_id).first()
    
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Задача не найдена",
        )
    
    # Проверяем принадлежность задачи пользователю
    is_owner = False

    if task.message_id:
        # Проверяем через сообщение -> чат -> пользователь
        result = (
            db.query(Task)
            .join(Message, Task.message_id == Message.id)
            .join(Chat, Message.chat_id == Chat.id)
            .filter(
                Task.id == task_id,
                Chat.user_id == current_user.id
            )
            .first()
        )
        is_owner = result is not None

    if task.document_id and not is_owner:
        # Проверяем через документ -> чат -> пользователь
        from ...models.document import Document
        result = (
            db.query(Task)
            .join(Document, Task.document_id == Document.id)
            .join(Chat, Document.chat_id == Chat.id)
            .filter(
                Task.id == task_id,
                Chat.user_id == current_user.id
            )
            .first()
        )
        is_owner = result is not None

    if not is_owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ запрещён. Задача не принадлежит вам.",
        )
    
    # Собираем дополнительную информацию
    result_message_id = None
    error_message = None
    
    if task.status == TaskStatus.COMPLETED and task.message_id:
        # Ищем ответ ассистента
        assistant_message = (
            db.query(Message)
            .filter(
                Message.replied_to_id == task.message_id,
                Message.role == "assistant"
            )
            .order_by(Message.created_at.desc())
            .first()
        )
        if assistant_message:
            result_message_id = assistant_message.id
    
    if task.status == TaskStatus.FAILED:
        error_message = "Задача не выполнена. Попробуйте отправить сообщение повторно."
    
    return TaskStatusOut(
        id=task.id,
        type=task.type.value,
        status=task.status.value,
        message_id=task.message_id,
        document_id=task.document_id,
        created_at=task.created_at,
        updated_at=task.updated_at,
        result_message_id=result_message_id,
        error_message=error_message,
    )


@router.get("/{task_id}/poll", response_model=TaskStatusOut)
async def poll_task_status(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskStatusOut:
    """
    Получить статус задачи (polling endpoint).
    
    Аналогичен GET /api/tasks/{task_id}, но может использоваться
    для polling'а статуса в реальном времени.
    
    Требуется аутентификация (access токен).
    """
    return await get_task_status(
        task_id=task_id,
        current_user=current_user,
        db=db,
    )
