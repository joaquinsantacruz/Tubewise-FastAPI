"""migrate delivery messages into chat messages

Revision ID: 9bfdf7c9cdeb
Revises: 8aa7ac80ab61
Create Date: 2025-09-01 12:30:00.796258

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '9bfdf7c9cdeb'
down_revision: Union[str, None] = '8aa7ac80ab61'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1) Add type + task_id to chat_task_messages
    op.add_column("chat_task_messages", sa.Column("type", sa.String(), nullable=False, server_default="chat"))
    op.add_column("chat_task_messages", sa.Column("task_id", sa.Integer(), sa.ForeignKey("project_tasks.id", ondelete="CASCADE"), nullable=True))

    # 2) Modify task_attachments: replace delivery_message_id -> chat_message_id
    op.add_column("task_attachments", sa.Column("chat_message_id", sa.Integer(), sa.ForeignKey("chat_task_messages.id", ondelete="CASCADE"), nullable=True))
    op.drop_constraint("task_attachments_delivery_message_id_fkey", "task_attachments", type_="foreignkey")
    op.drop_column("task_attachments", "delivery_message_id")

    # 3) Modify task_external_links: replace delivery_message_id -> chat_message_id
    op.add_column("task_external_links", sa.Column("chat_message_id", sa.Integer(), sa.ForeignKey("chat_task_messages.id", ondelete="CASCADE"), nullable=True))
    op.drop_constraint("task_external_links_delivery_message_id_fkey", "task_external_links", type_="foreignkey")
    op.drop_column("task_external_links", "delivery_message_id")

    # 4) Drop deliverymessage table
    op.drop_table("deliverymessage")


def downgrade() -> None:
    # 1) Remove type + task_id from chat_task_messages
    op.drop_column("chat_task_messages", "type")
    op.drop_column("chat_task_messages", "task_id")

    # 2) Restore delivery_message_id in task_attachments
    op.add_column("task_attachments", sa.Column("delivery_message_id", sa.Integer(), sa.ForeignKey("deliverymessage.id", ondelete="CASCADE"), nullable=True))
    op.drop_constraint("task_attachments_chat_message_id_fkey", "task_attachments", type_="foreignkey")
    op.drop_column("task_attachments", "chat_message_id")

    # 3) Restore delivery_message_id in task_external_links
    op.add_column("task_external_links", sa.Column("delivery_message_id", sa.Integer(), sa.ForeignKey("deliverymessage.id", ondelete="CASCADE"), nullable=True))
    op.drop_constraint("task_external_links_chat_message_id_fkey", "task_external_links", type_="foreignkey")
    op.drop_column("task_external_links", "chat_message_id")

    # 4) Restore deliverymessage table
    op.create_table(
        "deliverymessage",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("task_id", sa.Integer(), sa.ForeignKey("project_tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )