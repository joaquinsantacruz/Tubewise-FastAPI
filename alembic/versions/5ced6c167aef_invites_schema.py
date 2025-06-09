"""invites schema

Revision ID: 5ced6c167aef
Revises: 9272f6e6d0d6
Create Date: 2025-06-05 13:27:10.990522
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '5ced6c167aef'
down_revision: Union[str, None] = '9272f6e6d0d6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'workspace_channel_invites',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('workspace_owner_id', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('user_invited_email', sa.String, nullable=False),
        sa.Column('workspace_channel_id', sa.Integer, sa.ForeignKey('workspace_channels.id'), nullable=False),
        sa.Column('invite_token', sa.String, nullable=False),
        sa.Column('status', sa.Enum('Pending', 'Accepted', 'Denied', name='invite_status_enum'), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('expires_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False)
    )

def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('workspace_channel_invites')
