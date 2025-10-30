"""add google tokens to workspace_channels

Revision ID: 23abd200f8ab
Revises: 6572195a0810
Create Date: 2025-10-27 18:14:17.822239

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '23abd200f8ab'
down_revision: Union[str, None] = '6572195a0810'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column('workspace_channels', sa.Column('google_acces_token', sa.String(), nullable=True))
    op.add_column('workspace_channels', sa.Column('google_refresh_token', sa.String(), nullable=True))
    op.add_column('workspace_channels', sa.Column('token_expiry', sa.DateTime(timezone=True), nullable=True))

def downgrade() -> None:
    op.drop_column('workspace_channels', 'google_acces_token')
    op.drop_column('workspace_channels', 'google_refresh_token')
    op.drop_column('workspace_channels', 'token_expiry')
