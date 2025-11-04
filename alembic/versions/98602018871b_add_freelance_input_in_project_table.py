"""add freelance input in project table

Revision ID: 98602018871b
Revises: 23abd200f8ab
Create Date: 2025-11-04 12:17:04.424291
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "98602018871b"
down_revision: Union[str, None] = "23abd200f8ab"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1️⃣ Agregar columna freelance
    op.add_column("projects", sa.Column("freelance", sa.Boolean(), nullable=True))

    # 2️⃣ Actualizar los projects con solo una task -> freelance = TRUE
    conn = op.get_bind()
    conn.execute(sa.text("""
        UPDATE projects
        SET freelance = TRUE
        WHERE id IN (
            SELECT project_id
            FROM project_tasks
            GROUP BY project_id
            HAVING COUNT(*) = 1
        )
    """))

    # 3️⃣ Asegurar que el resto quede como FALSE o NULL
    conn.execute(sa.text("""
        UPDATE projects
        SET freelance = FALSE
        WHERE freelance IS NULL
    """))


def downgrade() -> None:
    op.drop_column("projects", "freelance")
