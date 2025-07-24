"""remove_approved_status_from_task_statuses

Revision ID: ff4e8dcf0e81
Revises: 8ceff1599219
Create Date: 2025-07-24 12:49:02.309574

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ff4e8dcf0e81'
down_revision: Union[str, None] = '8ceff1599219'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # First, update any existing tasks with 'approved' status to 'completed'
    # Since we're removing approved (ID 4), move those tasks to completed (ID 6)
    op.execute("UPDATE project_tasks SET status_id = 6 WHERE status_id = 4")
    
    # Delete the 'approved' status record from task_statuses
    op.execute("DELETE FROM task_statuses WHERE name = 'approved'")
    
    # Temporarily disable foreign key constraint
    op.execute("ALTER TABLE project_tasks DROP CONSTRAINT project_tasks_status_id_fkey")
    
    # Now we can safely update the IDs
    # Update task_statuses IDs: modification_requested (5->4), completed (6->5)
    op.execute("UPDATE task_statuses SET id = 4 WHERE name = 'modification_requested'")
    op.execute("UPDATE task_statuses SET id = 5 WHERE name = 'completed'")
    
    # Update project_tasks to match the new IDs
    op.execute("UPDATE project_tasks SET status_id = 4 WHERE status_id = 5")  # modification_requested
    op.execute("UPDATE project_tasks SET status_id = 5 WHERE status_id = 6")  # completed
    
    # Re-enable foreign key constraint
    op.execute("ALTER TABLE project_tasks ADD CONSTRAINT project_tasks_status_id_fkey FOREIGN KEY (status_id) REFERENCES task_statuses(id)")
    
    # Drop and recreate the enum to remove 'approved'
    op.execute("ALTER TYPE task_status_enum RENAME TO task_status_enum_old")
    op.execute("CREATE TYPE task_status_enum AS ENUM ('not_started', 'in_progress', 'submitted', 'modification_requested', 'completed')")
    op.execute("ALTER TABLE task_statuses ALTER COLUMN name TYPE task_status_enum USING name::text::task_status_enum")
    op.execute("DROP TYPE task_status_enum_old")


def downgrade() -> None:
    """Downgrade schema."""
    # Recreate the enum with 'approved'
    op.execute("ALTER TYPE task_status_enum RENAME TO task_status_enum_old")
    op.execute("CREATE TYPE task_status_enum AS ENUM ('not_started', 'in_progress', 'submitted', 'approved', 'modification_requested', 'completed')")
    op.execute("ALTER TABLE task_statuses ALTER COLUMN name TYPE task_status_enum USING name::text::task_status_enum")
    op.execute("DROP TYPE task_status_enum_old")
    
    # Temporarily disable foreign key constraint
    op.execute("ALTER TABLE project_tasks DROP CONSTRAINT project_tasks_status_id_fkey")
    
    # Update project_tasks and task_statuses to make room for 'approved'
    # modification_requested: ID 4 -> ID 5
    op.execute("UPDATE project_tasks SET status_id = 5 WHERE status_id = 4")
    op.execute("UPDATE task_statuses SET id = 5 WHERE name = 'modification_requested'")
    
    # completed: ID 5 -> ID 6
    op.execute("UPDATE project_tasks SET status_id = 6 WHERE status_id = 5")
    op.execute("UPDATE task_statuses SET id = 6 WHERE name = 'completed'")
    
    # Insert the 'approved' status back
    op.execute("INSERT INTO task_statuses (id, name) VALUES (4, 'approved')")
    
    # Re-enable foreign key constraint
    op.execute("ALTER TABLE project_tasks ADD CONSTRAINT project_tasks_status_id_fkey FOREIGN KEY (status_id) REFERENCES task_statuses(id)")
