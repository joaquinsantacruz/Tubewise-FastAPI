"""add cascade on attachments and liks

Revision ID: cc8abab9f01e
Revises: 871d069c23df
Create Date: 2025-08-26 15:23:17.648022

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'cc8abab9f01e'
down_revision: Union[str, None] = '871d069c23df'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
