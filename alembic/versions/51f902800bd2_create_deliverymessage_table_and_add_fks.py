"""create deliverymessage table and add FKs

Revision ID: 51f902800bd2
Revises: f788b7f7447d
Create Date: 2025-08-28 20:20:11.970560

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '51f902800bd2'
down_revision = 'b0f3ebd36def' 
branch_labels = None
depends_on = None

def upgrade():
    # Crear la tabla deliverymessage
    op.create_table(
        'deliverymessage',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('task_id', sa.Integer, sa.ForeignKey('project_tasks.id', ondelete="CASCADE"), nullable=False),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id', ondelete="CASCADE"), nullable=False),
        sa.Column('message', sa.Text, nullable=False),
        sa.Column('type', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now(), nullable=False),
    )

    op.create_index('ix_deliverymessage_task_id', 'deliverymessage', ['task_id'])
    op.create_index('ix_deliverymessage_user_id', 'deliverymessage', ['user_id'])

    # Agregar columna delivery_message_id a attachments y links
    op.add_column(
        'task_attachments',
        sa.Column('delivery_message_id', sa.Integer, sa.ForeignKey("deliverymessage.id", ondelete="CASCADE"), nullable=True),
    )

    op.add_column(
        'task_external_links',
        sa.Column('delivery_message_id', sa.Integer, sa.ForeignKey("deliverymessage.id", ondelete="CASCADE"), nullable=True),
    )

def downgrade():
    op.drop_column('task_attachments', 'delivery_message_id')
    op.drop_column('task_external_links', 'delivery_message_id')
    op.drop_index('ix_deliverymessage_task_id', table_name="deliverymessage")
    op.drop_index('ix_deliverymessage_user_id', table_name="deliverymessage")
    op.drop_table('deliverymessage')