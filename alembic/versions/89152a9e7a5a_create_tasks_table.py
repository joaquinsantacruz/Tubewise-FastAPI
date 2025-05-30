"""create tasks table

Revision ID: 89152a9e7a5a
Revises: 9071ac3d979b
Create Date: 2025-05-30 14:14:39.203618

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '89152a9e7a5a'
down_revision: Union[str, None] = '9071ac3d979b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'tasks',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('title', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('due_date', sa.DateTime(), nullable=True),
        sa.Column(
            'status',
            sa.Integer(),
            nullable=False,
            server_default=sa.text('0'),
            comment='0 = PENDING, 1 = IN_PROGRESS, 2 = COMPLETED'
        ),
        sa.Column('project_id', sa.Integer(), sa.ForeignKey('project_details.id'), nullable=False),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('tasks')
