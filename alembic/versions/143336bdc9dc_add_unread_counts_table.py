"""add_unread_counts_table

Revision ID: 143336bdc9dc
Revises: 196009c2fc1f
Create Date: 2025-07-17 21:47:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '143336bdc9dc'
down_revision: Union[str, None] = '196009c2fc1f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Create unread_counts table
    op.create_table('unread_counts',
        sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.INTEGER(), nullable=False),
        sa.Column('thread_type', sa.VARCHAR(), nullable=False),
        sa.Column('thread_id', sa.INTEGER(), nullable=False),
        sa.Column('unread_count', sa.INTEGER(), nullable=False, default=0),
        sa.Column('last_read_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('is_read', sa.BOOLEAN(), nullable=False, default=False),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name='unread_counts_user_id_fkey'),
        sa.PrimaryKeyConstraint('id', name='unread_counts_pkey')
    )
    
    # Create unique index on (user_id, thread_type, thread_id)
    op.create_index('unread_counts_user_thread_unique', 'unread_counts', ['user_id', 'thread_type', 'thread_id'], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    # Drop the unique index
    op.drop_index('unread_counts_user_thread_unique', table_name='unread_counts')
    
    # Drop the unread_counts table
    op.drop_table('unread_counts')
