"""add project field to idea

Revision ID: 9b62aeb34a83
Revises: 
Create Date: 2025-05-26 11:35:58.882443

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy import Boolean


# revision identifiers, used by Alembic.
revision: str = '9b62aeb34a83'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('idea', sa.Column('project', sa.Boolean(), nullable=False, server_default='false'))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('idea', 'project')
