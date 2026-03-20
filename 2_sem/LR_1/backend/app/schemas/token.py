"""Схемы Pydantic для токенов."""

from pydantic import BaseModel


class Token(BaseModel):
    """Ответ с токенами."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Данные из декодированного токена."""
    user_id: str
    token_type: str | None = None
