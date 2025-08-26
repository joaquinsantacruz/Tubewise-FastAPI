"""merge heads

Revision ID: 077b836b77ff
Revises: 2903ee1d8f45, 37cbeb90583c
Create Date: 2025-08-26 14:20:17.014435

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '077b836b77ff'
down_revision: Union[str, None] = ('2903ee1d8f45', '37cbeb90583c')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
