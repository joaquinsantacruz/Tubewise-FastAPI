"""create tokens table

Revision ID: 42f814f0ce3f
Revises: 9272f6e6d0d6
Create Date: 2025-06-05 15:04:33.555101

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '42f814f0ce3f'
down_revision: Union[str, None] = '9272f6e6d0d6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'tokens',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('access_token', sa.String, nullable=False),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('tokens')
