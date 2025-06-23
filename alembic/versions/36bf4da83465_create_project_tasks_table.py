"""create project_tasks table

Revision ID: 36bf4da83465
Revises: dfb16b0639cf
Create Date: 2025-06-23 13:38:47.252344

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '36bf4da83465'
down_revision: Union[str, None] = 'dfb16b0639cf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    
    op.create_table(
        'project_templates',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String, nullable=False),
        sa.Column('channel_id', sa.Integer, sa.ForeignKey('workspace_channels.id'), nullable=True),
        sa.Column('created_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False)
    )
    
    op.add_column('projects', sa.Column('template_id', sa.Integer, sa.ForeignKey('project_templates.id'), nullable=True))

    op.create_table(
        'template_tasks',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String, nullable=False),
        sa.Column('template_id', sa.Integer, sa.ForeignKey('project_templates.id'), nullable=False)
    )
    
    op.create_table(
        'project_tasks',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('project_id', sa.Integer, sa.ForeignKey('projects.id'), nullable=False),
        sa.Column('template_task_id', sa.Integer, sa.ForeignKey('template_tasks.id'), nullable=True),
        sa.Column('is_from_template', sa.Boolean, nullable=False, default=False),
        sa.Column('name', sa.String, nullable=False),
        sa.Column('instruction', sa.Text, nullable=True),
        sa.Column('assignee_id', sa.Integer, sa.ForeignKey('users.id'), nullable=True),
        sa.Column('deadline', sa.Date, nullable=True),
        sa.Column('priority_id', sa.Integer, sa.ForeignKey('priorities.id'), nullable=False),
        sa.Column('status_id', sa.Integer, sa.ForeignKey('task_statuses.id'), nullable=False),
        sa.Column('created_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False)
    )
    
    # Update task_attachments table to reference project_tasks instead of tasks
    op.drop_constraint('task_attachments_task_id_fkey', 'task_attachments', type_='foreignkey')
    op.create_foreign_key(
        'task_attachments_task_id_fkey', 
        'task_attachments', 
        'project_tasks', 
        ['task_id'], 
        ['id']
    )

    op.add_column('task_attachments', sa.Column('file_name', sa.String, nullable=True))
    op.add_column('task_attachments', sa.Column('file_type', sa.String, nullable=True))
    
    op.create_table(
        'task_external_links',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('task_id', sa.Integer, sa.ForeignKey('project_tasks.id'), nullable=False),
        sa.Column('url', sa.String, nullable=False),
        sa.Column('url_description', sa.String, nullable=True),
        sa.Column('uploaded_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('uploaded_at', sa.DateTime, nullable=False)
    )

    op.drop_table('task_notes')
    op.drop_table('tasks')


def downgrade() -> None:
    """Downgrade schema."""
    
    # Drop new tables
    op.drop_table('task_external_links')
    op.drop_table('project_tasks')
    op.drop_table('template_tasks')
    op.drop_table('project_templates')
    
    # Remove template_id from projects table
    op.drop_column('projects', 'template_id')
    
    # Revert task_attachments changes
    op.drop_constraint('task_attachments_task_id_fkey', 'task_attachments', type_='foreignkey')
    op.drop_column('task_attachments', 'file_name')
    op.drop_column('task_attachments', 'file_type')
    
    # Recreate original foreign key constraint to tasks table
    op.create_foreign_key(
        'task_attachments_task_id_fkey', 
        'task_attachments', 
        'tasks', 
        ['task_id'], 
        ['id']
    )
