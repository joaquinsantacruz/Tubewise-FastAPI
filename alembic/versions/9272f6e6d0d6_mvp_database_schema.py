"""mvp database schema

Revision ID: 9272f6e6d0d6
Revises: 
Create Date: 2025-06-05 11:22:40.916979

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9272f6e6d0d6'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    from alembic import op
import sqlalchemy as sa


def upgrade() -> None:
    # ---------- USERS & WORKSPACES ----------
    op.create_table(
        'users',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String, nullable=False),
        sa.Column('email', sa.String, nullable=False, unique=True),
        sa.Column('hashed_password', sa.String, nullable=False),
        sa.Column('profile_picture', sa.String),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False)
    )

    op.create_table(
        'workspaces',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String, nullable=False),
        sa.Column('owner_id', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False)
    )

    # ---------- CHANNELS & ROLES ----------
    op.create_table(
        'workspace_channels',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('workspace_id', sa.Integer, sa.ForeignKey('workspaces.id'), nullable=False),
        sa.Column('channel_name', sa.String, nullable=False),
        sa.Column('youtube_channel_id', sa.String),
        sa.Column('logo', sa.String),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False)
    )

    op.create_table(
        'roles',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.Enum('channel_manager', 'collaborator', name='role_enum'), nullable=False)
    )

    op.create_table(
        'channel_users',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('channel_id', sa.Integer, sa.ForeignKey('workspace_channels.id'), nullable=False),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('role_id', sa.Integer, sa.ForeignKey('roles.id'), nullable=False),
        sa.Column('joined_at', sa.DateTime, nullable=False)
    )

    # ---------- PRIORITIES ----------
    op.create_table(
        'priorities',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.Enum('low', 'medium', 'high', name='priority_enum'), nullable=False)
    )

    # ---------- CATEGORIES & IDEA-CATEGORIES ----------
    op.create_table(
        'categories',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String, nullable=False),
        sa.Column('workspace_id', sa.Integer, sa.ForeignKey('workspaces.id'), nullable=False),
        sa.Column('created_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False)
    )

    op.create_table(
        'ideas',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('title', sa.String, nullable=False),
        sa.Column('summary', sa.Text),
        sa.Column('priority_id', sa.Integer, sa.ForeignKey('priorities.id'), nullable=False),
        sa.Column('channel_id', sa.Integer, sa.ForeignKey('workspace_channels.id'), nullable=False),
        sa.Column('created_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False)
    )

    op.create_table(
        'idea_categories',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('idea_id', sa.Integer, sa.ForeignKey('ideas.id'), nullable=False),
        sa.Column('category_id', sa.Integer, sa.ForeignKey('categories.id'), nullable=False)
    )

    # ---------- PROJECTS ----------
    op.create_table(
        'project_statuses',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.Enum('pending', 'in_progress', 'completed', name='project_status_enum'), nullable=False)
    )

    op.create_table(
        'projects',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('idea_id', sa.Integer, sa.ForeignKey('ideas.id'), nullable=False),
        sa.Column('channel_id', sa.Integer, sa.ForeignKey('workspace_channels.id'), nullable=False),
        sa.Column('publish_date', sa.Date),
        sa.Column('created_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('status_id', sa.Integer, sa.ForeignKey('project_statuses.id'), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False)
    )

    # ---------- TASKS & RELATED ----------
    op.create_table(
        'task_statuses',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.Enum('not_started', 'in_progress', 'submitted', 'approved', 'modification_requested', 'completed', name='task_status_enum'), nullable=False)
    )

    op.create_table(
        'tasks',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('project_id', sa.Integer, sa.ForeignKey('projects.id'), nullable=False),
        sa.Column('title', sa.String, nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('assignee_id', sa.Integer, sa.ForeignKey('users.id')),
        sa.Column('deadline', sa.Date),
        sa.Column('priority_id', sa.Integer, sa.ForeignKey('priorities.id'), nullable=False),
        sa.Column('status_id', sa.Integer, sa.ForeignKey('task_statuses.id'), nullable=False),
        sa.Column('created_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False)
    )

    op.create_table(
        'task_attachments',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('task_id', sa.Integer, sa.ForeignKey('tasks.id'), nullable=False),
        sa.Column('file_url', sa.String, nullable=False),
        sa.Column('uploaded_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('uploaded_at', sa.DateTime, nullable=False)
    )

    op.create_table(
        'task_notes',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('task_id', sa.Integer, sa.ForeignKey('tasks.id'), nullable=False),
        sa.Column('note_text', sa.Text, nullable=False),
        sa.Column('added_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('added_at', sa.DateTime, nullable=False)
    )

def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('task_notes')
    op.drop_table('task_attachments')
    op.drop_table('tasks')
    op.drop_table('task_statuses')
    op.drop_table('projects')
    op.drop_table('project_statuses')
    op.drop_table('idea_categories')
    op.drop_table('ideas')
    op.drop_table('categories')
    op.drop_table('priorities')
    op.drop_table('channel_users')
    op.drop_table('roles')
    op.drop_table('workspace_channels')
    op.drop_table('workspaces')
    op.drop_table('users')
