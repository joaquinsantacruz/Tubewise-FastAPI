"""add project field to ideas table

Revision ID: 9017ec6eb642
Revises: 42f814f0ce3f
Create Date: 2025-06-06 09:30:57.294571

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9017ec6eb642'
down_revision: Union[str, None] = '42f814f0ce3f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'idea_states',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.Enum('scrapped', 'idea', 'project', name='ideastate'), nullable=False, unique=True),
    )
    op.add_column('ideas', sa.Column('state_id', sa.Integer, sa.ForeignKey('idea_states.id'), nullable=True))       


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('ideas', 'state_id')
    op.drop_table('idea_states')