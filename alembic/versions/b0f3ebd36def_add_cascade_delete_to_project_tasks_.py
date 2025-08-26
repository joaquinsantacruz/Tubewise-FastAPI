"""add cascade delete to project tasks attachments and links

Revision ID: b0f3ebd36def
Revises: 2ddfd5401272
Create Date: 2025-08-26 15:25:02.326922

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b0f3ebd36def'
down_revision: Union[str, None] = '2ddfd5401272'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.drop_constraint("task_attachments_task_id_fkey", "task_attachments", type_="foreignkey")
    op.create_foreign_key(
        "task_attachments_task_id_fkey",
        "task_attachments", "project_tasks",
        ["task_id"], ["id"],
        ondelete="CASCADE"
    )

    op.drop_constraint("task_external_links_task_id_fkey", "task_external_links", type_="foreignkey")
    op.create_foreign_key(
        "task_external_links_task_id_fkey",
        "task_external_links", "project_tasks",
        ["task_id"], ["id"],
        ondelete="CASCADE"
    )



def downgrade():
    op.drop_constraint("task_attachments_task_id_fkey", "task_attachments", type_="foreignkey")
    op.create_foreign_key(
        "task_attachments_task_id_fkey",
        "task_attachments", "project_tasks",
        ["task_id"], ["id"]
    )

    op.drop_constraint("task_external_links_task_id_fkey", "task_external_links", type_="foreignkey")
    op.create_foreign_key(
        "task_external_links_task_id_fkey",
        "task_external_links", "project_tasks",
        ["task_id"], ["id"]
    )
