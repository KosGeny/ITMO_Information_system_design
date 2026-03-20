"""Эндпоинты для управления чатами."""

import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ...database import get_db
from ...models.user import User
from ...models.chat import Chat
from ...schemas.chat import ChatCreate, ChatResponse, ChatUpdate, ChatListResponse
from ..endpoints.auth import get_current_user

router = APIRouter(prefix="/chats", tags=["Chats"])


@router.get("", response_model=ChatListResponse)
async def get_chats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatListResponse:
    """
    Получить список всех чатов текущего пользователя.
    
    Чаты отсортированы по дате создания (от новых к старым).
    
    Требуется аутентификация (access токен).
    """
    chats = (
        db.query(Chat)
        .filter(Chat.user_id == current_user.id)
        .order_by(Chat.created_at.desc())
        .all()
    )
    
    return ChatListResponse(
        chats=[ChatResponse.model_validate(chat) for chat in chats],
        total=len(chats),
    )


@router.post("", response_model=ChatResponse, status_code=status.HTTP_201_CREATED)
async def create_chat(
    chat_data: ChatCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """
    Создать новый чат.
    
    - **title**: Заголовок чата (1-255 символов)
    
    Требуется аутентификация (access токен).
    """
    chat = Chat(
        title=chat_data.title,
        user_id=current_user.id,
    )
    db.add(chat)
    db.commit()
    db.refresh(chat)
    
    return ChatResponse.model_validate(chat)


@router.get("/{chat_id}", response_model=ChatResponse)
async def get_chat(
    chat_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """
    Получить конкретный чат по ID.
    
    Требуется аутентификация (access токен).
    Возвращает 404 если чат не найден или не принадлежит пользователю.
    """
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
    
    return ChatResponse.model_validate(chat)


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat(
    chat_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """
    Удалить чат по ID.
    
    Требуется аутентификация (access токен).
    Удаляет чат вместе со всеми сообщениями и документами (CASCADE).
    Возвращает 404 если чат не найден или не принадлежит пользователю.
    """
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
    
    db.delete(chat)
    db.commit()
