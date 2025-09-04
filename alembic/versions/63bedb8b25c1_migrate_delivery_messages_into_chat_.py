"""migrate delivery messages into chat messages

Revision ID: 63bedb8b25c1
Revises: 50706c5d1103
Create Date: 2025-09-01 12:16:20.277183

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '63bedb8b25c1'
down_revision: Union[str, None] = '50706c5d1103'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    pass

def downgrade():
    pass
