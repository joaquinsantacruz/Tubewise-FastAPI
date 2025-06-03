"""create project_details_tags table

Revision ID: 607763b0a14d
Revises: da166062594d
Create Date: 2025-06-03 10:43:02.474179

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '607763b0a14d'
down_revision: Union[str, None] = 'da166062594d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'project_details_tags',
        sa.Column('project_detail_id', sa.Integer, sa.ForeignKey('project_details.id'), primary_key=True),
        sa.Column('tag_id', sa.Integer, sa.ForeignKey('tags.id'), primary_key=True),
        sa.ForeignKeyConstraint(['project_detail_id'], ['project_details.id'], name='fk_project_detail_id'),
        sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], name='fk_tag_id'),
        sa.PrimaryKeyConstraint('project_detail_id', 'tag_id', name='pk_project_details_tags')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('project_details_tags')
