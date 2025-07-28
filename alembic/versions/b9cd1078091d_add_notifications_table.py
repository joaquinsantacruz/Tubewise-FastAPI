"""add_notifications_table

Revision ID: b9cd1078091d
Revises: 143336bdc9dc
Create Date: 2025-07-21 22:11:24.644646

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b9cd1078091d'
down_revision: Union[str, None] = '143336bdc9dc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('channel_id', sa.Integer(), nullable=True),
        sa.Column('is_broadcast', sa.Boolean(), nullable=False, default=False),
        sa.Column('type', sa.String(length=64), nullable=False),
        sa.Column('actor_id', sa.Integer(), nullable=True),
        sa.Column('object_type', sa.String(length=64), nullable=False),
        sa.Column('object_id', sa.Integer(), nullable=False),
        sa.Column('data', sa.dialects.postgresql.JSONB(), nullable=True),
        sa.Column('is_read', sa.Boolean(), nullable=False, default=False),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.TIMESTAMP(), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name='notifications_user_id_fkey'),
        sa.ForeignKeyConstraint(['actor_id'], ['users.id'], name='notifications_actor_id_fkey'),
        sa.PrimaryKeyConstraint('id', name='notifications_pkey')
    )
    op.create_index('ix_notifications_user_id', 'notifications', ['user_id'])
    op.create_index('ix_notifications_channel_id', 'notifications', ['channel_id'])
    op.create_index('ix_notifications_is_broadcast', 'notifications', ['is_broadcast'])
    op.create_index('ix_notifications_type', 'notifications', ['type'])
    op.create_index('ix_notifications_object_type_object_id', 'notifications', ['object_type', 'object_id'])

def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_notifications_object_type_object_id', table_name='notifications')
    op.drop_index('ix_notifications_type', table_name='notifications')
    op.drop_index('ix_notifications_is_broadcast', table_name='notifications')
    op.drop_index('ix_notifications_channel_id', table_name='notifications')
    op.drop_index('ix_notifications_user_id', table_name='notifications')
    op.drop_table('notifications')
