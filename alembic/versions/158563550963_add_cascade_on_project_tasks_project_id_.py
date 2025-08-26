"""add cascade on project_tasks.project_id-4

Revision ID: 158563550963
Revises: fae36784a1d0
Create Date: 2025-08-26 14:59:44.679002

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '158563550963'
down_revision: Union[str, None] = 'fae36784a1d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Quitar constraint existente en project_tasks.project_id
    op.drop_constraint(
        "project_tasks_project_id_fkey",
        "project_tasks",
        type_="foreignkey"
    )
    # Crear constraint con ON DELETE CASCADE
    op.create_foreign_key(
        "project_tasks_project_id_fkey",
        "project_tasks",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="CASCADE"
    )


def downgrade() -> None:
    # Revertir el CASCADE a su forma original (sin ondelete)
    op.drop_constraint(
        "project_tasks_project_id_fkey",
        "project_tasks",
        type_="foreignkey"
    )
    op.create_foreign_key(
        "project_tasks_project_id_fkey",
        "project_tasks",
        "projects",
        ["project_id"],
        ["id"]
    )
