"""merge branches

Revision ID: dfb16b0639cf
Revises: 5ced6c167aef, 9017ec6eb642
Create Date: 2025-06-09 10:50:50.952370

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'dfb16b0639cf'
down_revision: Union[str, None] = ('85a717fc564b', '9017ec6eb642')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
