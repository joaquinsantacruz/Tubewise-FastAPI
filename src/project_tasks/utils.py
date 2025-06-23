from typing import Optional
from sqlmodel import Session, select
from src.project_templates.models import TemplateTask
from src.project_tasks.models import ProjectTask
from datetime import datetime, timezone


def assign_tasks_to_project_from_template(
    project_id: int,
    template_id: int,
    session: Session,
    created_by: Optional[int] = None,
    default_priority_id: int = 1,
    default_status_id: int = 1,
) -> None:
    """
    Assigns all template_tasks from the given template to the project as project_tasks.

    Args:
        project_id (int): ID of the target project.
        template_id (int): ID of the template from which to copy tasks.
        session (Session): Active database session.
        created_by (Optional[int], optional): ID of the user who creates the tasks. Default None.
        default_priority_id (int, optional): Default priority ID. Default 1.
        default_status_id (int, optional): Default status ID. Default 1.
    """
    # Get template tasks
    template_tasks = session.exec(
        select(TemplateTask).where(TemplateTask.template_id == template_id)
    ).all()

    # Create a project_task for each template_task
    for template_task in template_tasks:
        project_task = ProjectTask(
            project_id=project_id,
            template_task_id=template_task.id,
            is_from_template=True,
            name=template_task.name,
            priority_id=default_priority_id,
            status_id=default_status_id,
            created_by=created_by,
            created_at=datetime.now(timezone.utc),
        )
        session.add(project_task)

    session.flush()
