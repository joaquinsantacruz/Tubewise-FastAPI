"""update task attachments to use S3 keys

Revision ID: fix_task_attachments_s3_keys
Revises: 5270070296a2
Create Date: 2025-07-17 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import os

# revision identifiers, used by Alembic.
revision: str = 'fix_task_attachments_s3_keys'
down_revision: Union[str, None] = '5270070296a2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Update task_attachments table to use S3 keys instead of full URLs."""
    # Add new columns
    op.add_column('task_attachments', sa.Column('s3_key', sa.String(), nullable=True))
    op.add_column('task_attachments', sa.Column('file_size', sa.Integer(), nullable=True))
    
    # Copy data from file_url to s3_key (assuming URLs contain S3 keys after last /)
    op.execute("""
        UPDATE task_attachments 
        SET s3_key = substring(file_url from '[^/]+$')
        WHERE file_url IS NOT NULL
    """)
    
    # Make file_name NOT NULL (set default for existing records)
    op.execute("""
        UPDATE task_attachments 
        SET file_name = 'unknown_file' 
        WHERE file_name IS NULL
    """)
    
    # Alter columns to enforce constraints
    op.alter_column('task_attachments', 'file_name', nullable=False)
    op.alter_column('task_attachments', 's3_key', nullable=False)
    
    # Drop the old file_url column
    op.drop_column('task_attachments', 'file_url')


def downgrade() -> None:
    """Revert task_attachments table changes."""
    # Add back file_url column
    op.add_column('task_attachments', sa.Column('file_url', sa.String(), nullable=True))
    
    # Copy data back from s3_key to file_url (construct basic URL)
    bucket_name = os.getenv('S3_TASK_ATTACHMENTS_BUCKET_NAME')
    op.execute(f"""
        UPDATE task_attachments 
        SET file_url = 'https://{bucket_name}.s3.amazonaws.com/' || s3_key
        WHERE s3_key IS NOT NULL
    """)
    
    # Make file_url NOT NULL and file_name nullable
    op.alter_column('task_attachments', 'file_url', nullable=False)
    op.alter_column('task_attachments', 'file_name', nullable=True)
    
    # Drop new columns
    op.drop_column('task_attachments', 'file_size')
    op.drop_column('task_attachments', 's3_key')
