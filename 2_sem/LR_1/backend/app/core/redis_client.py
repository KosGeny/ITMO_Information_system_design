"""Redis клиент для подключения к RQ очереди."""

import redis
from rq import Queue

from .config import settings


def get_redis_connection() -> redis.Redis:
    """
    Получить подключение к Redis.
    
    Returns:
        Redis connection object
    """
    return redis.from_url(
        settings.REDIS_URL,
        decode_responses=False,
    )


def get_queue() -> Queue:
    """
    Получить RQ очередь по умолчанию.
    
    Returns:
        RQ Queue object
    """
    return Queue(connection=get_redis_connection())


# Глобальный инстанс для переиспользования
_redis_connection: redis.Redis | None = None
_queue: Queue | None = None


def get_redis_client() -> redis.Redis:
    """Получить singleton Redis подключение."""
    global _redis_connection
    if _redis_connection is None:
        _redis_connection = get_redis_connection()
    return _redis_connection


def get_rq_queue() -> Queue:
    """Получить singleton RQ очередь."""
    global _queue
    if _queue is None:
        _queue = get_queue()
    return _queue
