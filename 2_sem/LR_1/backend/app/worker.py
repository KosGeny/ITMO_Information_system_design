"""Точка входа для запуска RQ worker.

Запуск:
    python -m app.worker
    
Или через RQ:
    rq worker --url redis://redis:6379/0 app.worker:worker_queues
    
Или через docker-compose (рекомендуется):
    docker-compose up worker
"""

import logging
import sys
import signal
from typing import List

import redis
from rq import Queue, Worker
from rq.job import Job
from rq.logutils import setup_loghandlers

from .core.config import settings
from .core.redis_client import get_redis_connection

# Импорт задач для регистрации
from .tasks import llm_tasks  # noqa: F401

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)

# Очереди для обработки
# Можно разделить на разные очереди по приоритету
DEFAULT_QUEUES = ["default"]


def create_worker(
    queues: List[str] | None = None,
    connection: redis.Redis | None = None,
) -> Worker:
    """
    Создать и настроить RQ worker.
    
    Args:
        queues: Список имён очередей для обработки
        connection: Redis подключение (создаётся новое если не указано)
    
    Returns:
        Настроенный экземпляр Worker
    """
    if connection is None:
        connection = get_redis_connection()
    
    if queues is None:
        queues = DEFAULT_QUEUES
    
    # Создаём очереди
    queue_objects = [Queue(name=q, connection=connection) for q in queues]
    
    logger.info(f"Создание worker для очередей: {queues}")
    
    # Создаём worker
    worker = Worker(
        queues=queue_objects,
        connection=connection,
        log_job_description=True,
        job_monitoring_interval=60,
    )
    
    # Настраиваем обработчики сигналов для graceful shutdown
    def shutdown_handler(signum, frame):
        logger.info("Получен сигнал остановки, завершаем работу...")
        worker.stop()
    
    signal.signal(signal.SIGTERM, shutdown_handler)
    signal.signal(signal.SIGINT, shutdown_handler)
    
    return worker


def run_worker(
    queues: List[str] | None = None,
    burst: bool = False,
    logging_level: str = "INFO",
) -> None:
    """
    Запустить worker в цикле обработки задач.
    
    Args:
        queues: Список имён очередей
        burst: Если True, обработать только текущие задачи и выйти
        logging_level: Уровень логирования
    """
    # Настраиваем логирование RQ
    setup_loghandlers(logging_level)
    
    logger.info("=" * 50)
    logger.info("LegalAssist AI RQ Worker")
    logger.info("=" * 50)
    logger.info(f"Redis URL: {settings.REDIS_URL}")
    logger.info(f"Очереди: {queues or DEFAULT_QUEUES}")
    logger.info(f"Режим: {'burst' if burst else 'permanent'}")
    logger.info("=" * 50)
    
    worker = create_worker(queues=queues)
    
    # Запускаем worker
    try:
        worker.work(
            burst=burst,
            logging_level=logging_level,
            date_format="%Y-%m-%d %H:%M:%S",
            log_format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )
    except KeyboardInterrupt:
        logger.info("Worker остановлен пользователем")
    except Exception as e:
        logger.error(f"Ошибка в worker: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="LegalAssist AI RQ Worker")
    parser.add_argument(
        "--queues", "-q",
        type=str,
        default="default",
        help="Очереди для обработки (через запятую)",
    )
    parser.add_argument(
        "--burst", "-b",
        action="store_true",
        help="Режим burst (обработать и выйти)",
    )
    parser.add_argument(
        "--logging-level", "-l",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Уровень логирования",
    )
    
    args = parser.parse_args()
    
    queues = [q.strip() for q in args.queues.split(",")]
    
    run_worker(
        queues=queues,
        burst=args.burst,
        logging_level=args.logging_level,
    )
