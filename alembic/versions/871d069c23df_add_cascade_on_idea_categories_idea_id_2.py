"""add cascade on idea_categories.idea_id-2

Revision ID: 871d069c23df
Revises: 037f7fdb6f23
Create Date: 2025-08-26 15:16:39.360448

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '871d069c23df'
down_revision: Union[str, None] = '037f7fdb6f23'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
