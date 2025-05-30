"""create password_resets table

Revision ID: 593a51422460
Revises: fc3dc38ead0e
Create Date: 2025-05-30 14:44:38.938543

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '593a51422460'
down_revision: Union[str, None] = 'fc3dc38ead0e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'password_resets',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('token', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used', sa.Boolean(), nullable=False, server_default=sa.text('false')),
    )
    op.create_index('ix_password_reset_email', 'password_resets', ['email'])
    op.create_index('ix_password_reset_token', 'password_resets', ['token'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_password_reset_token', table_name='password_resets')
    op.drop_index('ix_password_reset_email', table_name='password_resets')
    op.drop_table('password_resets')
