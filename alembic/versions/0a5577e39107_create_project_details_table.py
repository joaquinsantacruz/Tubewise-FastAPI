"""create project_details table

Revision ID: 0a5577e39107
Revises: 2ceb42ab7a09
Create Date: 2025-05-30 13:39:12.622261

"""
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0a5577e39107'
down_revision: Union[str, None] = '2ceb42ab7a09'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'project_details',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('publish_date', sa.Date(), nullable=True),
        sa.Column('reschedulable', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('steps_amount', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('status', sa.Integer(), nullable=False),
        sa.Column('idea_id', sa.Integer(), sa.ForeignKey('ideas.id'), unique=True, index=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, default=datetime.now(timezone.utc)),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc)),
        sa.CheckConstraint('status IN (0, 1, 2)', name='ck_project_detail_status_valid')
    )
    op.create_index('ix_project_detail_idea_id', 'project_details', ['idea_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_project_detail_idea_id', table_name='project_details')
    op.drop_table('project_details')
