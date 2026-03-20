"""API модуль."""

from fastapi import APIRouter

from .endpoints import auth_router, chats_router, messages_router, documents_router, tasks_router

api_router = APIRouter(prefix="/api")

# Подключение роутеров
api_router.include_router(auth_router)
api_router.include_router(chats_router)
api_router.include_router(messages_router)
api_router.include_router(documents_router)
api_router.include_router(tasks_router)

__all__ = ["api_router"]
