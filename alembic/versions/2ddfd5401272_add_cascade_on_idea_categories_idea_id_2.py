"""add cascade on idea_categories.idea_id-2

Revision ID: 2ddfd5401272
Revises: cc8abab9f01e
Create Date: 2025-08-26 15:24:16.111044

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2ddfd5401272'
down_revision: Union[str, None] = 'cc8abab9f01e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
