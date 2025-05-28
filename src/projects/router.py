from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from typing import List, Optional
from sqlmodel import Session
from src.db import get_session
from src.projects.models import ProjectDetail, ProjectFile
from src.tags.models import Tag, ProjectTag
from src.projects.utils import (
    get_project_with_validation,
    filter_projects,
    mark_project_complete,
    validate_file_upload,
    validate_user_channel_access
)
from src.auth.utils import get_current_user
from src.users.models import User
from datetime import date

router = APIRouter()

@router.post("/", response_model=ProjectDetail, status_code=status.HTTP_201_CREATED)
def create_project(
    idea_id: int = Form(...),
    publish_date: Optional[date] = Form(None),
    reschedulable: bool = Form(True),
    steps_amount: int = Form(0),
    tag_ids: Optional[List[int]] = Form(None),
    files: Optional[List[UploadFile]] = File(None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Validar acceso a la idea
    from src.ideas.models import Idea
    idea = session.get(Idea, idea_id)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    validate_user_channel_access(current_user.id, idea.channel_id, session)
    # Crear el proyecto
    project = ProjectDetail(
        idea_id=idea_id,
        publish_date=publish_date,
        reschedulable=reschedulable,
        steps_amount=steps_amount
    )
    session.add(project)
    session.commit()
    session.refresh(project)
    # Asociar tags
    if tag_ids:
        for tag_id in tag_ids:
            session.add(ProjectTag(project_id=project.id, tag_id=tag_id))
        session.commit()
    # Guardar archivos (mock, reemplazar por S3 en producción)
    if files:
        for file in files:
            validate_file_upload(file)
            file_path = f"/mock/path/{file.filename}"
            pf = ProjectFile(file_name=file.filename, file_path=file_path, project_id=project.id)
            session.add(pf)
        session.commit()
    return project

@router.get("/", response_model=List[ProjectDetail])
def list_projects(
    phase: Optional[str] = None,
    tag: Optional[int] = None,
    owner: Optional[int] = None,
    category: Optional[str] = None,
    publish_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    return filter_projects(session, current_user.id, phase, tag, owner, category, publish_date)

@router.get("/{id}", response_model=ProjectDetail)
def get_project(id: int, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return get_project_with_validation(id, current_user.id, session)

@router.put("/{id}", response_model=ProjectDetail)
def update_project(id: int, project_update: ProjectDetail, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    project = get_project_with_validation(id, current_user.id, session)
    update_data = project_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)
    session.add(project)
    session.commit()
    session.refresh(project)
    return project

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(id: int, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    project = get_project_with_validation(id, current_user.id, session)
    session.delete(project)
    session.commit()
    return None

@router.post("/{id}/complete", status_code=status.HTTP_200_OK)
def complete_project(id: int, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    project = get_project_with_validation(id, current_user.id, session)
    mark_project_complete(project, session)
    return {"message": "Project marked as complete"}
