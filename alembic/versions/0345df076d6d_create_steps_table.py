"""create steps table

Revision ID: 0345df076d6d
Revises: 888e78c1f9cb
Create Date: 2025-06-03 14:39:58.698757

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0345df076d6d'
down_revision: Union[str, None] = '888e78c1f9cb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'steps',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('status', sa.Integer, nullable=False, default=0),
        sa.CheckConstraint('status >= 0 AND status <= 3', name='check_status_range')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('steps')
