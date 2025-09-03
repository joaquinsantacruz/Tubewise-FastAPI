"""migrate delivery -> chat messages

Revision ID: 4bfaca65567b
Revises: 9bfdf7c9cdeb
Create Date: 2025-09-01 12:41:17.562191

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '4bfaca65567b'
down_revision: Union[str, None] = '9bfdf7c9cdeb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


from alembic import op
import sqlalchemy as sa


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass

    # --- task_attachments ---
    with op.batch_alter_table("task_attachments") as batch:
        # eliminar columna si existe
        try:
            batch.drop_constraint(
                "task_attachments_delivery_message_id_fkey", type_="foreignkey"
            )
        except Exception:
            print("FK task_attachments_delivery_message_id_fkey ya no existe")

        try:
            batch.drop_column("delivery_message_id")
        except Exception:
            print("Columna delivery_message_id ya no existe en task_attachments")

    # --- task_external_links ---
    with op.batch_alter_table("task_external_links") as batch:
        try:
            batch.drop_constraint(
                "task_external_links_delivery_message_id_fkey", type_="foreignkey"
            )
        except Exception:
            print("FK task_external_links_delivery_message_id_fkey ya no existe")

        try:
            batch.drop_column("delivery_message_id")
        except Exception:
            print("Columna delivery_message_id ya no existe en task_external_links")

    # --- drop deliverymessage table ---
    try:
        op.drop_table("deliverymessage")
    except Exception:
        print("Tabla deliverymessage ya no existe")

    # --- recreate deliverymessage table ---
    op.create_table(
        "deliverymessage",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "task_id",
            sa.Integer(),
            sa.ForeignKey("project_tasks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    # --- restore delivery_message_id in task_attachments ---
    with op.batch_alter_table("task_attachments") as batch:
        batch.add_column(sa.Column("delivery_message_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            "task_attachments_delivery_message_id_fkey",
            "deliverymessage",
            ["delivery_message_id"],
            ["id"],
            ondelete="CASCADE",
        )

    # --- restore delivery_message_id in task_external_links ---
    with op.batch_alter_table("task_external_links") as batch:
        batch.add_column(sa.Column("delivery_message_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            "task_external_links_delivery_message_id_fkey",
            "deliverymessage",
            ["delivery_message_id"],
            ["id"],
            ondelete="CASCADE",
        )