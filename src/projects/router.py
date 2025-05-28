from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from typing import List, Optional
from sqlmodel import Session, select
from src.db import get_session
from src.projects.models import ProjectDetail, ProjectFile
from src.tags.models import Tag, ProjectTag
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
    session: Session = Depends(get_session)
):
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
    session: Session = Depends(get_session)
):
    query = select(ProjectDetail)
    # Filtros básicos (mock, ajustar según modelo real)
    if publish_date:
        query = query.where(ProjectDetail.publish_date == publish_date)
    # Filtro por tags
    if tag:
        query = query.join(ProjectTag, ProjectTag.project_id == ProjectDetail.id).where(ProjectTag.tag_id == tag)
    # Otros filtros pueden agregarse aquí
    projects = session.exec(query).all()
    return projects

@router.get("/{id}", response_model=ProjectDetail)
def get_project(id: int, session: Session = Depends(get_session)):
    project = session.get(ProjectDetail, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.put("/{id}", response_model=ProjectDetail)
def update_project(id: int, project_update: ProjectDetail, session: Session = Depends(get_session)):
    project = session.get(ProjectDetail, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    update_data = project_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)
    session.add(project)
    session.commit()
    session.refresh(project)
    return project

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(id: int, session: Session = Depends(get_session)):
    project = session.get(ProjectDetail, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    session.delete(project)
    session.commit()
    return None

@router.post("/{id}/complete", status_code=status.HTTP_200_OK)
def complete_project(id: int, session: Session = Depends(get_session)):
    project = session.get(ProjectDetail, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    # Aquí puedes cambiar el estado del proyecto a 'completo' o 'production-ready'
    # project.status = 'complete'  # Si tienes un campo status
    session.add(project)
    session.commit()
    return {"message": "Project marked as complete"}
