"""create idea_categories table

Revision ID: 888e78c1f9cb
Revises: ff9af78f7e0f
Create Date: 2025-06-03 14:08:13.785952

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '888e78c1f9cb'
down_revision: Union[str, None] = 'ff9af78f7e0f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'idea_categories',
        sa.Column('idea_id', sa.Integer, sa.ForeignKey('ideas.id'), primary_key=True),
        sa.Column('category_id', sa.Integer, sa.ForeignKey('categories.id'), primary_key=True),
        sa.PrimaryKeyConstraint('idea_id', 'category_id', name='pk_idea_categories'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    pass
