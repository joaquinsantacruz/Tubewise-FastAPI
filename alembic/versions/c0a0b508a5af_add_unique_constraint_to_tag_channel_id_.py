"""add unique constraint to tag (channel_id, name)

Revision ID: c0a0b508a5af
Revises: 
Create Date: 2025-05-28 11:34:46.124319

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c0a0b508a5af'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_unique_constraint(
        "uq_tag_channel_id_name",  # Nombre de la restricción
        "tag",                     # Nombre de la tabla
        ["channel_id", "name"]     # Columnas que deben ser únicas juntas
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        "uq_tag_channel_id_name",
        "tag",
        type_="unique"
    )