"""add cascade on project_tasks.project_id-5

Revision ID: cdd1bd5092d0
Revises: 158563550963
Create Date: 2025-08-26 15:02:52.409828

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'cdd1bd5092d0'
down_revision: Union[str, None] = '158563550963'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop old constraint
    op.drop_constraint("projects_idea_id_fkey", "projects", type_="foreignkey")
    # Add new one with cascade
    op.create_foreign_key(
        "projects_idea_id_fkey",
        "projects",
        "ideas",
        ["idea_id"],
        ["id"],
        ondelete="CASCADE"
    )
    # Lo mismo con project_tasks.project_id, chat_project_threads.project_id, etc.



def downgrade() -> None:
    op.drop_constraint("projects_idea_id_fkey", "projects", type_="foreignkey")
    op.create_foreign_key(
        "projects_idea_id_fkey",
        "projects",
        "ideas",
        ["idea_id"],
        ["id"]
    )
    # revertís los demás también
