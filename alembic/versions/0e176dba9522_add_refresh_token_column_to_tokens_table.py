"""add_refresh_token_column_to_tokens_table

Revision ID: 0e176dba9522
Revises: 36bf4da83465
Create Date: 2025-07-01 10:50:08.191082

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0e176dba9522'
down_revision: Union[str, None] = '36bf4da83465'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'tokens',
        sa.Column(
            'refresh_token',
            sa.String(length=255),
            nullable=True,
            comment='Refresh token for the user session'
        )
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('tokens', 'refresh_token')
