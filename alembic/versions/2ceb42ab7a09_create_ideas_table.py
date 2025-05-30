"""create ideas table

Revision ID: 2ceb42ab7a09
Revises: 58bbc24dd047
Create Date: 2025-05-30 13:35:51.098052

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2ceb42ab7a09'
down_revision: Union[str, None] = '58bbc24dd047'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'ideas',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('priority', sa.Integer, nullable=False, server_default='0'),  # Enum como int
        sa.Column('project', sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('channel_id', sa.Integer, sa.ForeignKey('channels.id'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_idea_user_id', 'ideas', ['user_id'])
    op.create_index('ix_idea_channel_id', 'ideas', ['channel_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_idea_channel_id', table_name='ideas')
    op.drop_index('ix_idea_user_id', table_name='ideas')
    op.drop_table('ideas')
