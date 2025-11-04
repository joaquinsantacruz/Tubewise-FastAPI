"""add freelance input in project table

Revision ID: 98602018871b
Revises: 23abd200f8ab
Create Date: 2025-11-04 12:17:04.424291

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '98602018871b'
down_revision: Union[str, None] = '23abd200f8ab'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("projects", sa.Column("freelance", sa.Boolean(), nullable=True))
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
