"""Add last_sent_at to invites

Revision ID: 8ceff1599219
Revises: d07161524ca3
Create Date: 2025-07-23 15:11:18.254857

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8ceff1599219'
down_revision: Union[str, None] = 'd07161524ca3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade():
    op.add_column('workspace_channel_invites', sa.Column('last_sent_at', sa.DateTime(), nullable=True))

    op.create_unique_constraint(
        'unique_invite',
        'workspace_channel_invites',
        ['workspace_channel_id', 'user_invited_email']
    )
def downgrade():
    op.drop_column('workspace_channel_invites', 'last_sent_at')
    op.drop_constraint(
        'unique_invite',
        'workspace_channel_invites',
        type_='unique'
    )