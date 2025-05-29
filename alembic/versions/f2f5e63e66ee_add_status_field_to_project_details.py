"""add status field to project_details

Revision ID: f2f5e63e66ee
Revises: 83ee4c05b76d
Create Date: 2025-05-29 14:52:57.501364

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f2f5e63e66ee'
down_revision: Union[str, None] = '83ee4c05b76d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('video_project_details',
        sa.Column('status', sa.Integer(), nullable=False, server_default='0')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('video_project_details', 'status')