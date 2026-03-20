"""Схемы Pydantic для приложения."""

from .token import Token, TokenData
from .user import UserBase, UserCreate, UserLogin, UserResponse, UserInDB
from .chat import ChatBase, ChatCreate, ChatUpdate, ChatResponse, ChatListResponse
from .message import (
    MessageRole,
    MessageStatus,
    MessageBase,
    MessageCreate,
    MessageResponse,
    MessageWithTask,
    MessageListResponse,
)
from .document import (
    DocumentBase,
    DocumentCreate,
    DocumentUpdate,
    DocumentResponse,
    DocumentShortResponse,
    DocumentListResponse,
    DocumentUploadResponse,
)
from .task import (
    TaskStatusEnum,
    TaskTypeEnum,
    TaskBase,
    TaskStatusOut,
    TaskListResponse,
)

__all__ = [
    "Token",
    "TokenData",
    "UserBase",
    "UserCreate",
    "UserLogin",
    "UserResponse",
    "UserInDB",
    "ChatBase",
    "ChatCreate",
    "ChatUpdate",
    "ChatResponse",
    "ChatListResponse",
    "MessageRole",
    "MessageStatus",
    "MessageBase",
    "MessageCreate",
    "MessageResponse",
    "MessageWithTask",
    "MessageListResponse",
    "DocumentBase",
    "DocumentCreate",
    "DocumentUpdate",
    "DocumentResponse",
    "DocumentShortResponse",
    "DocumentListResponse",
    "DocumentUploadResponse",
    "TaskStatusEnum",
    "TaskTypeEnum",
    "TaskBase",
    "TaskStatusOut",
    "TaskListResponse",
]
