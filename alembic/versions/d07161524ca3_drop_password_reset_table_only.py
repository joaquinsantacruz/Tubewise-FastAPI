"""drop_password_reset_table_only

Revision ID: d07161524ca3
Revises: fix_task_attachments_s3_keys
Create Date: 2025-07-18 16:21:53.687247

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd07161524ca3'
down_revision: Union[str, None] = 'fix_task_attachments_s3_keys'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Drop password_reset table if it exists
    op.execute("DROP TABLE IF EXISTS password_reset CASCADE")


def downgrade() -> None:
    """Downgrade schema."""
    # Recreate password_reset table for downgrade
    op.create_table(
        'password_reset',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('token', sa.String(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('used', sa.Boolean(), nullable=False, server_default='false'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('ix_password_reset_email', 'email'),
        sa.Index('ix_password_reset_token', 'token')
    )
