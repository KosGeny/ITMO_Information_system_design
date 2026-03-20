"""init

Revision ID: 001_initial
Revises: 
Create Date: 2026-03-18 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Создаём ENUM типы с проверкой существования через raw SQL
    conn = op.get_bind()
    
    # Проверяем и создаём messagerole
    result = conn.execute(sa.text("SELECT 1 FROM pg_type WHERE typname = 'messagerole'")).fetchone()
    if not result:
        conn.execute(sa.text("CREATE TYPE messagerole AS ENUM ('user', 'assistant')"))
    
    # Проверяем и создаём messagestatus
    result = conn.execute(sa.text("SELECT 1 FROM pg_type WHERE typname = 'messagestatus'")).fetchone()
    if not result:
        conn.execute(sa.text("CREATE TYPE messagestatus AS ENUM ('pending', 'sent', 'generated')"))
    
    # Проверяем и создаём tasktype
    result = conn.execute(sa.text("SELECT 1 FROM pg_type WHERE typname = 'tasktype'")).fetchone()
    if not result:
        conn.execute(sa.text("CREATE TYPE tasktype AS ENUM ('generate_response', 'process_document', 'analyze_text')"))
    
    # Проверяем и создаём taskstatus
    result = conn.execute(sa.text("SELECT 1 FROM pg_type WHERE typname = 'taskstatus'")).fetchone()
    if not result:
        conn.execute(sa.text("CREATE TYPE taskstatus AS ENUM ('queued', 'processing', 'completed', 'failed')"))
    
    # Таблица users
    op.create_table('users',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)
    
    # Таблица chats
    op.create_table('chats',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_chats_user_id'), 'chats', ['user_id'], unique=False)
    
    # Таблица messages
    op.create_table('messages',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('chat_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role', postgresql.ENUM('user', 'assistant', name='messagerole', create_type=False), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('status', postgresql.ENUM('pending', 'sent', 'generated', name='messagestatus', create_type=False), nullable=False),
        sa.Column('replied_to_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['chat_id'], ['chats.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['replied_to_id'], ['messages.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_messages_chat_id'), 'messages', ['chat_id'], unique=False)

    # Таблица documents
    op.create_table('documents',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('chat_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('file_name', sa.String(length=255), nullable=False),
        sa.Column('extracted_text', sa.Text(), nullable=False),
        sa.Column('uploaded_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['chat_id'], ['chats.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_documents_chat_id'), 'documents', ['chat_id'], unique=False)

    # Таблица tasks
    op.create_table('tasks',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('type', postgresql.ENUM('generate_response', 'process_document', 'analyze_text', name='tasktype', create_type=False), nullable=False),
        sa.Column('status', postgresql.ENUM('queued', 'processing', 'completed', 'failed', name='taskstatus', create_type=False), nullable=False),
        sa.Column('message_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['message_id'], ['messages.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tasks_status'), 'tasks', ['status'], unique=False)
    op.create_index(op.f('ix_tasks_message_id'), 'tasks', ['message_id'], unique=False)
    op.create_index(op.f('ix_tasks_document_id'), 'tasks', ['document_id'], unique=False)


def downgrade() -> None:
    # Удаляем таблицы в обратном порядке (с учётом FK)
    op.drop_table('tasks')
    op.drop_table('documents')
    op.drop_table('messages')
    op.drop_table('chats')
    op.drop_table('users')
    
    # Удаляем ENUM типы
    sa.Enum(name='taskstatus').drop(op.get_bind())
    sa.Enum(name='tasktype').drop(op.get_bind())
    sa.Enum(name='messagestatus').drop(op.get_bind())
    sa.Enum(name='messagerole').drop(op.get_bind())
