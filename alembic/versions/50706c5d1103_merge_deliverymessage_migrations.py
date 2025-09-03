"""merge deliverymessage migrations

Revision ID: 50706c5d1103
Revises: 51f902800bd2, f788b7f7447d
Create Date: 2025-09-01 12:13:54.096082

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '50706c5d1103'
down_revision: Union[str, None] = ('51f902800bd2', 'f788b7f7447d')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
