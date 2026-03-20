import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import String, DateTime, ForeignKey, Enum as SQLEnum, ARRAY
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


class TaskType(str, Enum):
    """Тип задачи."""
    GENERATE_RESPONSE = "generate_response"
    PROCESS_DOCUMENT = "process_document"
    ANALYZE_TEXT = "analyze_text"


class TaskStatus(str, Enum):
    """Статус задачи."""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Task(Base):
    """Модель асинхронной задачи (RQ)."""
    
    __tablename__ = "tasks"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    type: Mapped[TaskType] = mapped_column(
        SQLEnum(TaskType, name='tasktype', create_type=False, values_callable=lambda x: [e.value for e in x]),
        nullable=False
    )
    status: Mapped[TaskStatus] = mapped_column(
        SQLEnum(TaskStatus, name='taskstatus', create_type=False, values_callable=lambda x: [e.value for e in x]),
        default=TaskStatus.QUEUED,
        nullable=False,
        index=True
    )
    message_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    document_ids: Mapped[list[uuid.UUID] | None] = mapped_column(
        ARRAY(UUID(as_uuid=True)),
        nullable=True,
        default=list,
        comment="Список ID документов, прикреплённых к сообщению"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    # Связи
    message: Mapped["Message | None"] = relationship(
        "Message",
        back_populates="task"
    )
    document: Mapped["Document | None"] = relationship(
        "Document",
        back_populates="task"
    )
    
    def __repr__(self) -> str:
        return f"<Task(id={self.id}, type={self.type}, status={self.status})>"
