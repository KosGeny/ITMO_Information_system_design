"""Модуль безопасности: хэширование паролей и JWT токены."""

from datetime import datetime, timedelta
from typing import Any

from jose import jwt, JWTError
from passlib.context import CryptContext

from ..schemas.token import TokenData

# Настройки
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

# Контекст для хэширования паролей
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверить пароль против хэша."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Создать хэш пароля."""
    return pwd_context.hash(password)


def create_access_token(
    subject: str | Any,
    secret_key: str,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Создать access JWT токен.

    Args:
        subject: Субъект токена (обычно user_id)
        secret_key: Секретный ключ для подписи
        expires_delta: Время жизни токена

    Returns:
        Закодированный JWT токен
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "access"
    }
    return jwt.encode(to_encode, secret_key, algorithm=ALGORITHM)


def create_refresh_token(
    subject: str | Any,
    secret_key: str,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Создать refresh JWT токен.

    Args:
        subject: Субъект токена (обычно user_id)
        secret_key: Секретный ключ для подписи
        expires_delta: Время жизни токена

    Returns:
        Закодированный JWT токен
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "refresh"
    }
    return jwt.encode(to_encode, secret_key, algorithm=ALGORITHM)


def decode_token(token: str, secret_key: str) -> TokenData | None:
    """
    Декодировать и проверить JWT токен.
    
    Args:
        token: JWT токен
        secret_key: Секретный ключ для проверки
    
    Returns:
        TokenData с user_id или None если токен невалиден
    """
    try:
        payload = jwt.decode(token, secret_key, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        token_type: str = payload.get("type")
        
        if user_id is None:
            return None
        
        return TokenData(user_id=user_id, token_type=token_type)
    except JWTError:
        return None


def create_token_pair(user_id: str, secret_key: str) -> dict[str, str]:
    """
    Создать пару access + refresh токенов.
    
    Args:
        user_id: ID пользователя
        secret_key: Секретный ключ
    
    Returns:
        Словарь с access и refresh токенами
    """
    access_token = create_access_token(
        subject=user_id,
        secret_key=secret_key
    )
    refresh_token = create_refresh_token(
        subject=user_id,
        secret_key=secret_key
    )
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }
