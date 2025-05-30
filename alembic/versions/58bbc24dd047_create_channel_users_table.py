"""create channel_users table

Revision ID: 58bbc24dd047
Revises: aabb30371510
Create Date: 2025-05-30 13:31:14.064310

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '58bbc24dd047'
down_revision: Union[str, None] = 'aabb30371510'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'channel_users',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('channel_id', sa.Integer, sa.ForeignKey('channels.id'), nullable=False, index=True),
        sa.Column('creator', sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column('joined_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('user_id', 'channel_id', name='uq_channel_users_user_channel')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_channeluser_channel_id', table_name='channel_users')
    op.drop_index('ix_channeluser_user_id', table_name='channel_users')
    op.drop_table('channel_users')
