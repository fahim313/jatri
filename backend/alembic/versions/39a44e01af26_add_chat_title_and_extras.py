"""add chat title and extras

Revision ID: 39a44e01af26
Revises: 3d1f9e6e0528
Create Date: 2026-11-28 22:59:39.523612

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '39a44e01af26'
down_revision: str | Sequence[str] | None = '3d1f9e6e0528'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'conversations',
        sa.Column('title', sa.String(length=120), nullable=True),
    )
    op.add_column(
        'messages',
        sa.Column('extras', sa.JSON(), nullable=True),
    )

   
    op.execute(
        sa.text(
            """
            UPDATE conversations
            SET title = (
                SELECT substr(
                    btrim(regexp_replace(m.content, '[[:space:]]+', ' ', 'g')),
                    1,
                    60
                )
                FROM messages m
                WHERE m.conversation_id = conversations.id
                  AND m.role = 'user'
                ORDER BY m.created_at ASC, m.id ASC
                LIMIT 1
            )
            WHERE title IS NULL
            """
        )
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('messages', 'extras')
    op.drop_column('conversations', 'title')