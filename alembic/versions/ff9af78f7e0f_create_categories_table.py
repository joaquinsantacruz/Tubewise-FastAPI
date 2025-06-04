"""create categories table

Revision ID: ff9af78f7e0f
Revises: 607763b0a14d
Create Date: 2025-06-03 14:00:35.952627

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ff9af78f7e0f'
down_revision: Union[str, None] = '607763b0a14d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'categories',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('name', sa.String(100), nullable=False, index=True),
        sa.Column('color_code', sa.String(7), nullable=True, default=None),
        sa.Column('idea_id', sa.Integer, sa.ForeignKey('ideas.id'), nullable=False, index=True),
        sa.Column('channel_id', sa.Integer, sa.ForeignKey('channels.id'), nullable=False, index=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('categories')
