import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import String, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


class MessageRole(str, Enum):
    """Роль отправителя сообщения."""
    USER = "user"
    ASSISTANT = "assistant"


class MessageStatus(str, Enum):
    """Статус сообщения."""
    PENDING = "pending"
    SENT = "sent"
    GENERATED = "generated"


class Message(Base):
    """Модель сообщения в чате."""
    
    __tablename__ = "messages"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    chat_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chats.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    role: Mapped[MessageRole] = mapped_column(
        SQLEnum(MessageRole, name='messagerole', create_type=False, values_callable=lambda x: [e.value for e in x]),
        nullable=False
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
    status: Mapped[MessageStatus] = mapped_column(
        SQLEnum(MessageStatus, name='messagestatus', create_type=False, values_callable=lambda x: [e.value for e in x]),
        default=MessageStatus.PENDING,
        nullable=False
    )
    replied_to_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    
    # Связи
    chat: Mapped["Chat"] = relationship(
        "Chat",
        back_populates="messages"
    )
    replied_to: Mapped["Message | None"] = relationship(
        "Message",
        remote_side="Message.id",
        backref="replies"
    )
    task: Mapped["Task | None"] = relationship(
        "Task",
        back_populates="message",
        uselist=False,
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Message(id={self.id}, role={self.role}, status={self.status})>"
