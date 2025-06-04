"""create project_details_steps table

Revision ID: b5225922dbc6
Revises: 0345df076d6d
Create Date: 2025-06-03 15:01:01.816611

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b5225922dbc6'
down_revision: Union[str, None] = '0345df076d6d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'project_details_steps',
        sa.Column('project_detail_id', sa.Integer, sa.ForeignKey('project_details.id'), primary_key=True),
        sa.Column('step_id', sa.Integer, sa.ForeignKey('steps.id'), primary_key=True),
        sa.Column('order', sa.Integer, nullable=False, default=0),
        sa.PrimaryKeyConstraint('project_detail_id', 'step_id'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('project_details_steps')
