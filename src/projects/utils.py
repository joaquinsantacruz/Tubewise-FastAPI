from sqlmodel import Session, select
from fastapi import HTTPException, status, UploadFile
from typing import Optional, List
from src.projects.models import ProjectDetail, ProjectFile
from src.tags.models import Tag, ProjectTag
from src.channels.models import ChannelUser
from src.ideas.models import Idea
from datetime import date

def check_user_channel_access(user_id: int, channel_id: int, session: Session) -> bool:
    stmt = select(ChannelUser).where(ChannelUser.user_id == user_id, ChannelUser.channel_id == channel_id)
    return session.exec(stmt).first() is not None

def validate_user_channel_access(user_id: int, channel_id: int, session: Session) -> None:
    if not check_user_channel_access(user_id, channel_id, session):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not have access to this channel")

def get_project_with_validation(project_id: int, user_id: int, session: Session) -> ProjectDetail:
    project = session.get(ProjectDetail, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    # Validar acceso a la idea base
    idea = session.exec(select(Idea).where(Idea.id == project.idea_id)).first()
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found for this project")
    validate_user_channel_access(user_id, idea.channel_id, session)
    return project

def filter_projects(
    session: Session,
    user_id: int,
    phase: Optional[str] = None,
    tag: Optional[int] = None,
    owner: Optional[int] = None,
    category: Optional[str] = None,
    publish_date: Optional[date] = None
) -> List[ProjectDetail]:
    query = select(ProjectDetail)
    # Filtros por publish_date
    if publish_date:
        query = query.where(ProjectDetail.publish_date == publish_date)
    # Filtro por tag
    if tag:
        query = query.join(ProjectTag, ProjectTag.project_id == ProjectDetail.id).where(ProjectTag.tag_id == tag)
    # Filtros adicionales pueden implementarse aquí
    projects = session.exec(query).all()
    # Validar acceso a cada proyecto
    result = []
    for project in projects:
        idea = session.exec(select(Idea).where(Idea.id == project.idea_id)).first()
        if idea and check_user_channel_access(user_id, idea.channel_id, session):
            result.append(project)
    return result

def mark_project_complete(project: ProjectDetail, session: Session):
    # Aquí deberías actualizar el estado del proyecto (ejemplo: status = 'complete')
    # project.status = 'complete'
    session.add(project)
    session.commit()
    return project

def validate_file_upload(file: UploadFile):
    # Validar tipo y tamaño de archivo (mock)
    if not file.filename:
        raise HTTPException(status_code=400, detail="Invalid file name")
    # Puedes agregar validaciones de tipo y tamaño aquí
    return True
