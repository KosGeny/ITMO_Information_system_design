"""Эндпоинты для управления сообщениями в чате."""

import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from rq import Queue

from ...database import get_db
from ...models.user import User
from ...models.chat import Chat
from ...models.message import Message, MessageStatus
from ...models.task import Task, TaskType, TaskStatus
from ...schemas.message import MessageCreate, MessageResponse, MessageListResponse
from ...core.redis_client import get_rq_queue
from ..endpoints.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chats/{chat_id}/messages", tags=["Messages"])


@router.post("", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    chat_id: uuid.UUID,
    message_data: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    queue: Queue = Depends(get_rq_queue),
) -> MessageResponse:
    """
    Отправить сообщение в чат.

    - **content**: Текст сообщения (1-50000 символов)
    - **document_ids**: Список UUID документов для контекста (опционально)

    Логика:
    1. Проверяет существование чата и принадлежность пользователю
    2. Сохраняет сообщение пользователя в БД (role='user', status='sent')
    3. Создаёт задачу в БД (type='llm_generation', status='queued')
    4. Ставит задачу в очередь RQ
    5. Возвращает сообщение и task_id

    Требуется аутентификация (access токен).

    Все операции (сообщение + задача) выполняются в одной транзакции.
    """
    logger.info(f"Получен запрос на отправку сообщения в чат {chat_id}")
    logger.info(f"Данные сообщения: content={message_data.content[:50]}..., document_ids={message_data.document_ids}")
    
    # Проверяем чат
    logger.info(f"Проверка чата {chat_id} для пользователя {current_user.id}")
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id, Chat.user_id == current_user.id)
        .first()
    )
    if chat is None:
        logger.warning(f"Чат {chat_id} не найден или не принадлежит пользователю")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Чат не найден",
        )
    logger.info(f"Чат найден: {chat.title}")

    # Валидируем документы если указаны
    document_ids = message_data.document_ids
    if document_ids:
        logger.info(f"Валидация документов: {document_ids}")
        from ...models.document import Document
        valid_docs = (
            db.query(Document.id)
            .filter(
                Document.id.in_(document_ids),
                Document.chat_id == chat_id
            )
            .all()
        )
        valid_ids = {str(doc.id) for doc in valid_docs}
        invalid_ids = set(str(uid) for uid in document_ids) - valid_ids
        logger.info(f"Валидные документы: {valid_ids}, невалидные: {invalid_ids}")

        if invalid_ids:
            logger.warning(f"Найдены невалидные документы: {invalid_ids}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Документы не найдены: {', '.join(invalid_ids)}",
            )

    try:
        logger.info("Создание сообщения в БД...")
        # Создаём сообщение пользователя
        user_message = Message(
            chat_id=chat_id,
            role="user",
            content=message_data.content,
            status=MessageStatus.SENT,
        )
        db.add(user_message)
        db.flush()  # Получаем ID сообщения до commit
        logger.info(f"Сообщение создано с ID: {user_message.id}")

        logger.info("Создание задачи в БД...")
        # Создаём задачу
        task = Task(
            type=TaskType.GENERATE_RESPONSE,
            status=TaskStatus.QUEUED,
            message_id=user_message.id,
            document_ids=document_ids if document_ids else None,
        )
        db.add(task)
        db.flush()  # Получаем ID задачи
        logger.info(f"Задача создана с ID: {task.id}")

        logger.info("Коммит транзакции...")
        # Коммитим транзакцию — теперь сообщение и задача сохранены
        db.commit()
        logger.info("Транзакция закоммичена")

        logger.info(f"Постановка задачи в очередь RQ. message_id={user_message.id}, chat_id={chat_id}")
        # Ставим задачу в очередь RQ (после коммита!)
        # Используем строковое имя функции для надёжности
        job = queue.enqueue(
            "app.tasks.llm_tasks.generate_llm_response",
            message_id=str(user_message.id),
            chat_id=str(chat_id),
            document_ids=[str(doc_id) for doc_id in document_ids] if document_ids else None,
            job_timeout=300,  # 5 минут на генерацию
            # retry параметр вызывает проблемы с сериализацией, поэтому не используем
            on_failure="app.tasks.llm_tasks.handle_task_failure",  # Обработчик ошибок
        )
        logger.info(f"Задача поставлена в очередь RQ. job_id={job.id}")

        logger.info(f"Конвертация ENUM полей для ответа. role={user_message.role}, status={user_message.status}")
        logger.info(f"Has role.value: {hasattr(user_message.role, 'value')}, Has status.value: {hasattr(user_message.status, 'value')}")
        
        # Возвращаем ответ - конвертируем ENUM в строки
        logger.info("Формирование ответа...")
        response_data = MessageResponse(
            id=user_message.id,
            chat_id=user_message.chat_id,
            role=user_message.role.value if hasattr(user_message.role, 'value') else str(user_message.role),
            content=user_message.content,
            status=user_message.status.value if hasattr(user_message.status, 'value') else str(user_message.status),
            replied_to_id=user_message.replied_to_id,
            created_at=user_message.created_at,
            document_ids=[str(doc_id) for doc_id in document_ids] if document_ids else [],
            task_id=task.id,
        )
        logger.info(f"Ответ сформирован успешно: {response_data}")
        return response_data

    except Exception as e:
        logger.error(f"Ошибка при отправке сообщения: {type(e).__name__}: {str(e)}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при отправке сообщения: {str(e)}",
        )


@router.get("", response_model=MessageListResponse)
async def get_messages(
    chat_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 50,
    offset: int = 0,
) -> MessageListResponse:
    """
    Получить список сообщений чата.
    
    - **limit**: Максимальное количество сообщений (default: 50)
    - **offset**: Смещение для пагинации (default: 0)
    
    Сообщения возвращаются в хронологическом порядке (от старых к новым).
    
    Требуется аутентификация (access токен).
    """
    logger.info(f"Получение сообщений для чата {chat_id}")
    # Проверяем чат
    logger.info(f"Проверка чата {chat_id} для пользователя {current_user.id}")
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id, Chat.user_id == current_user.id)
        .first()
    )
    if chat is None:
        logger.warning(f"Чат {chat_id} не найден или не принадлежит пользователю")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Чат не найден",
        )
    logger.info(f"Чат найден: {chat.title}")

    # Получаем сообщения
    logger.info(f"Запрос сообщений из БД...")
    messages = (
        db.query(Message)
        .filter(Message.chat_id == chat_id)
        .order_by(Message.created_at.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    logger.info(f"Получено {len(messages)} сообщений")

    # Считаем общее количество
    total = (
        db.query(Message)
        .filter(Message.chat_id == chat_id)
        .count()
    )
    logger.info(f"Общее количество: {total}")

    try:
        logger.info("Формирование ответа MessageListResponse...")
        # Получаем задачи для сообщений чтобы извлечь document_ids
        message_ids = [msg.id for msg in messages]
        tasks = (
            db.query(Task)
            .filter(Task.message_id.in_(message_ids))
            .all()
        )
        # Создаём маппинг message_id -> document_ids
        message_doc_map = {
            str(task.message_id): [str(doc_id) for doc_id in task.document_ids]
            for task in tasks
            if task.document_ids
        }
        
        response_data = MessageListResponse(
            messages=[
                MessageResponse(
                    id=msg.id,
                    chat_id=msg.chat_id,
                    role=msg.role.value if hasattr(msg.role, 'value') else str(msg.role),
                    status=msg.status.value if hasattr(msg.status, 'value') else str(msg.status),
                    content=msg.content,
                    replied_to_id=msg.replied_to_id,
                    created_at=msg.created_at,
                    document_ids=message_doc_map.get(str(msg.id), []),
                )
                for msg in messages
            ],
            total=total,
        )
        logger.info(f"Ответ сформирован: {response_data}")
        return response_data
    except Exception as e:
        logger.error(f"Ошибка при формировании ответа: {type(e).__name__}: {str(e)}", exc_info=True)
        raise


@router.get("/{message_id}", response_model=MessageResponse)
async def get_message(
    chat_id: uuid.UUID,
    message_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """
    Получить конкретное сообщение по ID.
    
    Требуется аутентификация (access токен).
    Возвращает 404 если сообщение не найдено или чат не принадлежит пользователю.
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
    
    # Получаем сообщение
    message = (
        db.query(Message)
        .filter(Message.id == message_id, Message.chat_id == chat_id)
        .first()
    )
    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Сообщение не найдено",
        )
    
    return MessageResponse.model_validate(message)
