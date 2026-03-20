"""add_task_document_ids

Revision ID: 002_add_task_document_ids
Revises: 001_initial
Create Date: 2026-03-20 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002_add_task_document_ids'
down_revision: Union[str, None] = '001_initial'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Добавляем колонку document_ids в таблицу tasks
    op.add_column(
        'tasks',
        sa.Column(
            'document_ids',
            sa.ARRAY(postgresql.UUID(as_uuid=True)),
            nullable=True,
            comment='Список ID документов, прикреплённых к сообщению'
        )
    )


def downgrade() -> None:
    # Удаляем колонку document_ids из таблицы tasks
    op.drop_column('tasks', 'document_ids')
