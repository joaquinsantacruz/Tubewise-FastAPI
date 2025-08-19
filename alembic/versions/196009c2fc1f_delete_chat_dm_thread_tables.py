"""delete_chat_dm_thread_tables

Revision ID: 196009c2fc1f
Revises: 5270070296a2
Create Date: 2025-07-17 20:55:00.707015

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '196009c2fc1f'
down_revision: Union[str, None] = '5270070296a2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Drop chat_dm_messages table first (due to foreign key constraint)
    op.drop_table('chat_dm_messages')
    
    # Drop chat_dm_threads table
    op.drop_table('chat_dm_threads')


def downgrade() -> None:
    """Downgrade schema."""
    # Recreate chat_dm_threads table
    op.create_table('chat_dm_threads',
        sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False),
        sa.Column('workspace_id', sa.INTEGER(), nullable=False),
        sa.Column('user1_id', sa.INTEGER(), nullable=False),
        sa.Column('user2_id', sa.INTEGER(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.ForeignKeyConstraint(['user1_id'], ['users.id'], name='chat_dm_threads_user1_id_fkey'),
        sa.ForeignKeyConstraint(['user2_id'], ['users.id'], name='chat_dm_threads_user2_id_fkey'),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], name='chat_dm_threads_workspace_id_fkey'),
        sa.PrimaryKeyConstraint('id', name='chat_dm_threads_pkey')
    )
    
    # Recreate chat_dm_messages table
    op.create_table('chat_dm_messages',
        sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False),
        sa.Column('thread_id', sa.INTEGER(), nullable=False),
        sa.Column('sender_id', sa.INTEGER(), nullable=False),
        sa.Column('content', sa.VARCHAR(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.ForeignKeyConstraint(['sender_id'], ['users.id'], name='chat_dm_messages_sender_id_fkey'),
        sa.ForeignKeyConstraint(['thread_id'], ['chat_dm_threads.id'], name='chat_dm_messages_thread_id_fkey'),
        sa.PrimaryKeyConstraint('id', name='chat_dm_messages_pkey')
    )
