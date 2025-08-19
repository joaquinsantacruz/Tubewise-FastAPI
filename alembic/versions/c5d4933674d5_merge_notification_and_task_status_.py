"""merge notification and task status migrations

Revision ID: c5d4933674d5
Revises: b9cd1078091d, ff4e8dcf0e81
Create Date: 2025-07-29 23:39:38.629512

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c5d4933674d5'
down_revision: Union[str, None] = ('b9cd1078091d', 'ff4e8dcf0e81')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
