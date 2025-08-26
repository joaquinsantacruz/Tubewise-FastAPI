"""add cascade on idea_categories.idea_id

Revision ID: f3be75b0150a
Revises: cdd1bd5092d0
Create Date: 2025-08-26 15:08:47.991656
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'f3be75b0150a'
down_revision: Union[str, None] = 'cdd1bd5092d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Borrar constraint existente
    op.drop_constraint("idea_categories_idea_id_fkey", "idea_categories", type_="foreignkey")

    # Crear constraint con CASCADE
    op.create_foreign_key(
        "idea_categories_idea_id_fkey",
        "idea_categories",
        "ideas",
        ["idea_id"],
        ["id"],
        ondelete="CASCADE"
    )


def downgrade() -> None:
    # Volver a constraint sin cascade
    op.drop_constraint("idea_categories_idea_id_fkey", "idea_categories", type_="foreignkey")
    op.create_foreign_key(
        "idea_categories_idea_id_fkey",
        "idea_categories",
        "ideas",
        ["idea_id"],
        ["id"]
    )
