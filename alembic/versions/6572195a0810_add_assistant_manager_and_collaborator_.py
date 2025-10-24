"""add assistant_manager and collaborator to role_enum

Revision ID: 6572195a0810
Revises: 4bfaca65567b
Create Date: 2025-10-22 13:49:58.409856

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6572195a0810'
down_revision: Union[str, None] = '4bfaca65567b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE role_enum ADD VALUE IF NOT EXISTS 'assistant_manager'")
    op.execute("ALTER TYPE role_enum ADD VALUE IF NOT EXISTS 'collaborator'")
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
