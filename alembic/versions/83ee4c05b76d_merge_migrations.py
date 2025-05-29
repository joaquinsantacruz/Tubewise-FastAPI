"""merge migrations

Revision ID: 83ee4c05b76d
Revises: 52e56cb5dc4f, c0a0b508a5af
Create Date: 2025-05-29 14:52:06.501293

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '83ee4c05b76d'
down_revision: Union[str, None] = ('52e56cb5dc4f', 'c0a0b508a5af')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
