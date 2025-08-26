"""add cascade on project_tasks.project_id-3

Revision ID: fae36784a1d0
Revises: 077b836b77ff
Create Date: 2025-08-26 14:39:04.708092
"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "fae36784a1d0"
down_revision: Union[str, None] = "077b836b77ff"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # chat_groups -> chat_group_messages
    op.drop_constraint(
        "chat_group_messages_group_id_fkey", "chat_group_messages", type_="foreignkey"
    )
    op.create_foreign_key(
        "chat_group_messages_group_id_fkey",
        "chat_group_messages",
        "chat_groups",
        ["group_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # projects -> chat_project_threads
    op.drop_constraint(
        "chat_project_threads_project_id_fkey",
        "chat_project_threads",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "chat_project_threads_project_id_fkey",
        "chat_project_threads",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # chat_project_threads -> chat_project_messages
    op.drop_constraint(
        "chat_project_messages_thread_id_fkey",
        "chat_project_messages",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "chat_project_messages_thread_id_fkey",
        "chat_project_messages",
        "chat_project_threads",
        ["thread_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # project_tasks -> chat_task_threads
    op.drop_constraint(
        "chat_task_threads_task_id_fkey", "chat_task_threads", type_="foreignkey"
    )
    op.create_foreign_key(
        "chat_task_threads_task_id_fkey",
        "chat_task_threads",
        "project_tasks",
        ["task_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # chat_task_threads -> chat_task_messages
    op.drop_constraint(
        "chat_task_messages_thread_id_fkey",
        "chat_task_messages",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "chat_task_messages_thread_id_fkey",
        "chat_task_messages",
        "chat_task_threads",
        ["thread_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # project_tasks -> projects
    op.drop_constraint(
        "project_tasks_project_id_fkey", "project_tasks", type_="foreignkey"
    )
    op.create_foreign_key(
        "project_tasks_project_id_fkey",
        "project_tasks",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    """Downgrade schema."""

    # project_tasks -> projects
    op.drop_constraint(
        "project_tasks_project_id_fkey", "project_tasks", type_="foreignkey"
    )
    op.create_foreign_key(
        "project_tasks_project_id_fkey",
        "project_tasks",
        "projects",
        ["project_id"],
        ["id"],
    )

    # chat_task_threads -> chat_task_messages
    op.drop_constraint(
        "chat_task_messages_thread_id_fkey",
        "chat_task_messages",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "chat_task_messages_thread_id_fkey",
        "chat_task_messages",
        "chat_task_threads",
        ["thread_id"],
        ["id"],
    )

    # project_tasks -> chat_task_threads
    op.drop_constraint(
        "chat_task_threads_task_id_fkey", "chat_task_threads", type_="foreignkey"
    )
    op.create_foreign_key(
        "chat_task_threads_task_id_fkey",
        "chat_task_threads",
        "project_tasks",
        ["task_id"],
        ["id"],
    )

    # chat_project_threads -> chat_project_messages
    op.drop_constraint(
        "chat_project_messages_thread_id_fkey",
        "chat_project_messages",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "chat_project_messages_thread_id_fkey",
        "chat_project_messages",
        "chat_project_threads",
        ["thread_id"],
        ["id"],
    )

    # projects -> chat_project_threads
    op.drop_constraint(
        "chat_project_threads_project_id_fkey",
        "chat_project_threads",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "chat_project_threads_project_id_fkey",
        "chat_project_threads",
        "projects",
        ["project_id"],
        ["id"],
    )

    # chat_groups -> chat_group_messages
    op.drop_constraint(
        "chat_group_messages_group_id_fkey", "chat_group_messages", type_="foreignkey"
    )
    op.create_foreign_key(
        "chat_group_messages_group_id_fkey",
        "chat_group_messages",
        "chat_groups",
        ["group_id"],
        ["id"],
    )
