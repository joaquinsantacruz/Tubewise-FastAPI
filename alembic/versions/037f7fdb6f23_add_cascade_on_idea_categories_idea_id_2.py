"""add cascade on idea_categories.idea_id-2

Revision ID: 037f7fdb6f23
Revises: d16cd4771def
Create Date: 2025-08-26 15:15:45.631048

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '037f7fdb6f23'
down_revision: Union[str, None] = 'd16cd4771def'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
