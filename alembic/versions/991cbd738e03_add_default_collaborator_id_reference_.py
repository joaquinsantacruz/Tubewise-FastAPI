"""add default_collaborator_id - reference id to users table, auto_assign - boolean, order - number to template_tasks table

Revision ID: 991cbd738e03
Revises: 72c286dfc289
Create Date: 2025-07-08 16:00:36.298830

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '991cbd738e03'
down_revision: Union[str, None] = '72c286dfc289'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'template_tasks',
        sa.Column('default_collaborator_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True)
    )
    op.add_column(
        'template_tasks',
        sa.Column('auto_assign', sa.Boolean(), nullable=False, server_default='false')
    )
    op.add_column(
        'template_tasks',
        sa.Column('order', sa.Integer(), nullable=True)
    )


def downgrade() -> None:
    """Downgrade schema."""
    pass
