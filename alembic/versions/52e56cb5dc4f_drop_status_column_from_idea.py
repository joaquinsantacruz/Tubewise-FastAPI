"""drop status column from idea

Revision ID: 52e56cb5dc4f
Revises: 9b62aeb34a83
Create Date: 2025-05-26 13:37:48.949945

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '52e56cb5dc4f'
down_revision: Union[str, None] = '9b62aeb34a83'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_column('idea', 'status')



def downgrade() -> None:
    """Downgrade schema."""
    op.add_column('idea', sa.Column('status', sa.String(), nullable=False))

