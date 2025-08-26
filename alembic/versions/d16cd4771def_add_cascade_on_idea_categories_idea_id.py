"""add cascade on idea_categories.idea_id

Revision ID: d16cd4771def
Revises: f3be75b0150a
Create Date: 2025-08-26 15:13:23.277960

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd16cd4771def'
down_revision: Union[str, None] = 'f3be75b0150a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
