"""create delivery_messages table

Revision ID: 272dbe746c28
Revises: aed439291843
Create Date: 2025-08-27 20:51:25.138577

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '272dbe746c28'
down_revision: Union[str, None] = 'aed439291843'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "deliverymessage",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("task_id", sa.Integer, sa.ForeignKey("project_tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message", sa.Text, nullable=False),
        sa.Column("type", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_deliverymessage_task_id", "deliverymessage", ["task_id"])
    op.create_index("ix_deliverymessage_user_id", "deliverymessage", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_deliverymessage_task_id", table_name="deliverymessage")
    op.drop_index("ix_deliverymessage_user_id", table_name="deliverymessage")
    op.drop_table("deliverymessage")

