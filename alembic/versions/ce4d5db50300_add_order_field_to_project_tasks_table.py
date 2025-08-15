"""add_order_field_to_project_tasks_table

Revision ID: ce4d5db50300
Revises: c5d4933674d5
Create Date: 2025-08-15 12:15:46.370124

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ce4d5db50300'
down_revision: Union[str, None] = 'c5d4933674d5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('project_tasks', sa.Column('order', sa.Integer(), nullable=True, index=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('project_tasks', 'order')
