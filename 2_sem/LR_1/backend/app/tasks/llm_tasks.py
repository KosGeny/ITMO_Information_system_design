"""Задачи RQ для обработки LLM запросов."""

import logging
from typing import Optional
from datetime import datetime

import redis
from sqlalchemy.orm import Session
from rq import get_current_job
from rq.job import Job

from ..database import SessionLocal, engine
from ..models.message import Message, MessageStatus
from ..models.task import Task, TaskStatus, TaskType
from ..models.document import Document
from ..models.chat import Chat
from ..core.llm_client import create_llm_client, OllamaClient
from ..core.config import settings

logger = logging.getLogger(__name__)

# Константы
MAX_RETRIES = 3
DEFAULT_MODEL = "deepseek-r1:7b"
SYSTEM_PROMPT = """Вы — юридический помощник LegalAssist AI. 
Ваши задачи:
- Давать точные и понятные юридические консультации
- Ссылаться на предоставленные документы если они есть
- Если информации недостаточно — честно говорить об этом
- Отвечать на русском языке если вопрос задан на русском

Будьте профессиональны, но доступны для понимания."""


def generate_llm_response(
    message_id: str,
    chat_id: str,
    document_ids: Optional[list[str]] = None,
) -> str:
    """
    Задача RQ для генерации ответа LLM.
    
    Воркер:
    1. Создаёт новую сессию БД
    2. Извлекает сообщение пользователя, чат, документы
    3. Формирует промпт с контекстом документов
    4. Отправляет запрос к Ollama
    5. Сохраняет ответ ассистента
    6. Обновляет статус задачи
    
    Args:
        message_id: ID сообщения пользователя (UUID строка)
        chat_id: ID чата (UUID строка)
        document_ids: Список ID документов для контекста
    
    Returns:
        ID созданного сообщения с ответом ассистента
    
    Raises:
        Exception: При ошибке генерации
    """
    logger.info(f"Начало обработки задачи: message={message_id}, chat={chat_id}")

    # Создаём новую сессию БД для этой задачи
    db = SessionLocal()
    llm_client: Optional[OllamaClient] = None
    
    try:
        # Получаем задачу и обновляем статус
        task = db.query(Task).filter(Task.message_id == message_id).first()
        if not task:
            raise ValueError(f"Задача для сообщения {message_id} не найдена")
        
        task.status = TaskStatus.PROCESSING
        task.updated_at = datetime.utcnow()
        db.commit()
        
        # Получаем сообщение пользователя
        user_message = db.query(Message).filter(Message.id == message_id).first()
        if not user_message:
            raise ValueError(f"Сообщение {message_id} не найдено")
        
        if user_message.status != MessageStatus.SENT:
            logger.warning(f"Сообщение {message_id} имеет статус {user_message.status}")
        
        # Получаем чат
        chat = db.query(Chat).filter(Chat.id == chat_id).first()
        if not chat:
            raise ValueError(f"Чат {chat_id} не найден")
        
        # Собираем контекст из документов
        documents_context = ""
        if document_ids:
            # Конвертируем строки в UUID
            from uuid import UUID
            doc_uuids = [UUID(doc_id) for doc_id in document_ids]
            
            documents = (
                db.query(Document)
                .filter(Document.id.in_(doc_uuids))
                .all()
            )
            if documents:
                documents_context = "\n\n".join(
                    f"=== Документ: {doc.file_name} ===\n{doc.extracted_text}"
                    for doc in documents
                )
                logger.info(f"Добавлено {len(documents)} документов в контекст")
            else:
                logger.warning(f"Документы не найдены: {doc_uuids}")
        
        # Получаем историю чата для контекста (последние 10 сообщений)
        chat_history = (
            db.query(Message)
            .filter(Message.chat_id == chat_id, Message.id != message_id)
            .order_by(Message.created_at.desc())
            .limit(10)
            .all()
        )
        # Переворачиваем для правильного хронологического порядка
        chat_history = list(reversed(chat_history))
        
        # Формируем сообщения для Ollama
        messages = []
        
        # Системный промпт
        messages.append({"role": "system", "content": SYSTEM_PROMPT})
        
        # История чата
        for msg in chat_history:
            messages.append({"role": msg.role.value, "content": msg.content})
        
        # Текущий вопрос с контекстом документов
        user_content = user_message.content
        if documents_context:
            user_content = f"{documents_context}\n\nВопрос пользователя: {user_content}"
        
        messages.append({"role": "user", "content": user_content})
        
        logger.info(f"Отправка запроса к Ollama (сообщений: {len(messages)})")
        
        # Создаём клиент и отправляем запрос
        llm_client = create_llm_client()
        response_data = llm_client.chat(
            messages=messages,
            model=DEFAULT_MODEL,
        )
        
        assistant_content = response_data.get("message", {}).get("content", "")
        
        if not assistant_content:
            raise ValueError("Ollama вернул пустой ответ")
        
        logger.info(f"Получен ответ от Ollama ({len(assistant_content)} символов)")
        
        # Создаём сообщение ассистента
        assistant_message = Message(
            chat_id=chat_id,
            role="assistant",
            content=assistant_content,
            status=MessageStatus.GENERATED,
            replied_to_id=user_message.id,
        )
        db.add(assistant_message)
        
        # Обновляем задачу
        task.status = TaskStatus.COMPLETED
        task.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(assistant_message)
        
        logger.info(
            f"Задача завершена успешно: task={task.id}, "
            f"assistant_message={assistant_message.id}"
        )
        
        return str(assistant_message.id)
        
    except Exception as e:
        logger.error(
            f"Ошибка при генерации ответа: {type(e).__name__}: {str(e)}",
            exc_info=True,
        )
        # Откатываем транзакцию
        db.rollback()
        # Пробрасываем исключение для retry механизма RQ
        raise
        
    finally:
        db.close()
        if llm_client:
            llm_client.close()


def update_task_status_task(
    task_id: str,
    status: str,
) -> None:
    """
    Задача RQ для обновления статуса задачи.

    Args:
        task_id: ID задачи
        status: Новый статус
    """
    db = SessionLocal()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if task:
            task.status = TaskStatus(status)
            task.updated_at = datetime.utcnow()
            db.commit()
            logger.info(f"Статус задачи {task_id} обновлён на {status}")
    except Exception as e:
        logger.error(f"Ошибка обновления статуса задачи {task_id}: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def handle_task_failure(job: Job, connection: redis.Redis, *args, **kwargs) -> None:
    """
    Обработчик неудачного завершения задачи RQ.
    
    Вызывается когда все попытки выполнения исчерпаны.
    
    Args:
        job: RQ Job объект
        connection: Redis подключение
    """
    from rq import get_current_job
    
    job = get_current_job()
    if not job:
        return
    
    logger.error(f"Задача {job.id} окончательно провалилась после {job.retry_count} попыток")
    
    # Извлекаем аргументы задачи
    message_id = job.args[0] if job.args else None
    chat_id = job.args[1] if len(job.args) > 1 else None
    
    if not message_id or not chat_id:
        logger.error("Не удалось извлечь message_id или chat_id из задачи")
        return
    
    db = SessionLocal()
    try:
        # Обновляем задачу
        task = db.query(Task).filter(Task.message_id == message_id).first()
        if task:
            task.status = TaskStatus.FAILED
            task.updated_at = datetime.utcnow()
            
            # Получаем пользователя для создания сообщения
            chat = db.query(Chat).filter(Chat.id == chat_id).first()
            if chat:
                # Создаём сообщение об ошибке
                error_message = Message(
                    chat_id=chat_id,
                    role="assistant",
                    content=(
                        "Произошла ошибка при генерации ответа после нескольких попыток. "
                        "Пожалуйста, попробуйте ещё раз позже или обратитесь в поддержку."
                    ),
                    status=MessageStatus.GENERATED,
                    replied_to_id=message_id,
                )
                db.add(error_message)
            
            db.commit()
            logger.info(f"Задача {task.id} помечена как failed, создано сообщение об ошибке")
    except Exception as e:
        logger.error(f"Ошибка в handle_task_failure: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()


# Настройки retry для RQ
# Эти настройки применяются при постановке задачи в очередь
LLM_TASK_QUEUE_CONFIG = {
    "max_retries": MAX_RETRIES,
    "retry_interval": 60,  # 1 минута между попытками
}
