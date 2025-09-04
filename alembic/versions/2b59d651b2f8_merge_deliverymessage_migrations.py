"""merge deliverymessage migrations

Revision ID: 2b59d651b2f8
Revises: 345c36d7b32e, 50706c5d1103
Create Date: 2025-09-01 12:22:07.117177

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2b59d651b2f8'
down_revision: Union[str, None] = ('345c36d7b32e', '50706c5d1103')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
