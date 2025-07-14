"""merge heads

Revision ID: 5270070296a2
Revises: 2d57f3a228c7, 991cbd738e03
Create Date: 2025-07-11 12:11:49.738641

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5270070296a2'
down_revision: Union[str, None] = ('2d57f3a228c7', '991cbd738e03')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
