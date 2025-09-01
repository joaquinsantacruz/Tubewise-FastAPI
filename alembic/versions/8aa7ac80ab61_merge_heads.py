"""merge heads

Revision ID: 8aa7ac80ab61
Revises: 2b59d651b2f8, 63bedb8b25c1
Create Date: 2025-09-01 12:26:51.185960

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8aa7ac80ab61'
down_revision: Union[str, None] = ('2b59d651b2f8', '63bedb8b25c1')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
