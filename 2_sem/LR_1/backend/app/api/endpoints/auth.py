"""Эндпоинты аутентификации: регистрация, вход, refresh токенов."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from ...database import get_db
from ...models.user import User
from ...schemas.user import UserCreate, UserLogin, UserResponse
from ...schemas.token import Token
from ...core.security import (
    get_password_hash,
    verify_password,
    create_token_pair,
    decode_token,
    create_access_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)
from ...core.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Зависимость для получения текущего пользователя из токена.
    
    Используется в защищённых эндпоинтах.
    """
    token_data = decode_token(token, settings.SECRET_KEY)
    
    if token_data is None or token_data.token_type != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный или истёкший токен доступа",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = db.query(User).filter(User.id == token_data.user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: Session = Depends(get_db)) -> Token:
    """
    Регистрация нового пользователя.
    
    - **email**: Email пользователя (должен быть уникальным)
    - **password**: Пароль (минимум 8 символов)
    
    Возвращает пару access и refresh токенов.
    """
    # Проверка существования пользователя
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже существует",
        )
    
    # Создание пользователя
    user = User(
        email=user_data.email,
        password_hash=get_password_hash(user_data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Генерация токенов
    tokens = create_token_pair(str(user.id), settings.SECRET_KEY)
    return Token(**tokens)


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> Token:
    """
    Вход пользователя по email и паролю.
    
    - **username**: Email пользователя
    - **password**: Пароль
    
    Возвращает пару access и refresh токенов.
    """
    user = db.query(User).filter(User.email == form_data.username).first()
    
    if user is None or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    tokens = create_token_pair(str(user.id), settings.SECRET_KEY)
    return Token(**tokens)


@router.post("/refresh", response_model=Token)
async def refresh_token(token_data: dict, db: Session = Depends(get_db)) -> Token:
    """
    Обновление токенов по refresh токену.
    
    - **refresh_token**: Действующий refresh токен
    
    Возвращает новую пару access и refresh токенов.
    """
    refresh_token = token_data.get("refresh_token")
    
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Refresh токен не предоставлен",
        )
    
    decoded = decode_token(refresh_token, settings.SECRET_KEY)
    
    if decoded is None or decoded.token_type != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный или истёкший refresh токен",
        )
    
    # Проверка существования пользователя
    user = db.query(User).filter(User.id == decoded.user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден",
        )
    
    # Генерация новой пары токенов
    tokens = create_token_pair(str(user.id), settings.SECRET_KEY)
    return Token(**tokens)


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """
    Получить информацию о текущем пользователе.
    
    Защищённый эндпоинт (требуется access токен).
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        created_at=current_user.created_at,
    )
