"""create delivery_messages table

Revision ID: f788b7f7447d
Revises: 272dbe746c28
Create Date: 2025-08-27 22:52:35.964931

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f788b7f7447d'
down_revision: Union[str, None] = '272dbe746c28'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'task_attachments',
        sa.Column('delivery_message_id', sa.Integer, sa.ForeignKey("deliverymessage.id", ondelete="CASCADE"), nullable=True)
    )
    op.add_column(
        'task_external_links',
        sa.Column('delivery_message_id', sa.Integer, sa.ForeignKey("deliverymessage.id", ondelete="CASCADE"), nullable=True)
    )


def downgrade() -> None:
    op.drop_column('task_attachments', 'delivery_message_id')
    op.drop_column('task_external_links', 'delivery_message_id')

