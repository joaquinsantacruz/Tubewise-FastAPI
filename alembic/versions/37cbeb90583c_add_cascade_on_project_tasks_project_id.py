# alembic/versions/37cbeb90583c_add_cascade_on_project_tasks_project_id.py
from alembic import op

# IDs estándar de Alembic
revision = "37cbeb90583c"
down_revision = "ce4d5db50300"
branch_labels = None
depends_on = None

def upgrade():
    # nombre por defecto en Postgres (lo viste en el error)
    op.drop_constraint(
        "project_tasks_project_id_fkey",
        "project_tasks",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "project_tasks_project_id_fkey",
        "project_tasks",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="CASCADE",
    )

def downgrade():
    op.drop_constraint(
        "project_tasks_project_id_fkey",
        "project_tasks",
        type_="foreignkey",
    )
    op.create_foreign_key(
        "project_tasks_project_id_fkey",
        "project_tasks",
        "projects",
        ["project_id"],
        ["id"],
        ondelete=None,  # sin cascade
    )
