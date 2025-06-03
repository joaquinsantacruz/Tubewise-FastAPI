"""create project_files table

Revision ID: da166062594d
Revises: 593a51422460
Create Date: 2025-06-03 10:35:33.157526

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'da166062594d'
down_revision: Union[str, None] = '593a51422460'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'project_files',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('file_name', sa.String(length=60), nullable=False, index=True),
        sa.Column('file_path', sa.String(length=255), nullable=False),
        sa.Column('project_id', sa.Integer(), sa.ForeignKey('project_details.id'), nullable=False)
    )
    op.create_index('ix_project_file_project_id', 'project_files', ['project_id'])



def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('project_files')
