"""Эндпоинты API."""

from .auth import router as auth_router
from .chats import router as chats_router
from .messages import router as messages_router
from .documents import router as documents_router
from .tasks import router as tasks_router

__all__ = ["auth_router", "chats_router", "messages_router", "documents_router", "tasks_router"]
