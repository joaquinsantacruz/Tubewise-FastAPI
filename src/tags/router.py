from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from sqlmodel import Session, select
from src.db import get_session
from src.tags.models import Tag
from src.auth.utils import get_current_user

router = APIRouter()

@router.post("/", response_model=Tag, status_code=status.HTTP_201_CREATED)
def create_tag(
    tag: Tag,
    session: Session = Depends(get_session)
):
    # Verifica unicidad de (name, channel_id)
    existing = session.exec(select(Tag).where(Tag.name == tag.name, Tag.channel_id == tag.channel_id)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Tag with this name already exists in this channel")
    session.add(tag)
    session.commit()
    session.refresh(tag)
    return tag

@router.get("/", response_model=List[Tag])
def list_tags(
    session: Session = Depends(get_session),
    user = Depends(get_current_user)
):
    if not user or not hasattr(user, 'channel_id'):
        raise HTTPException(status_code=403, detail="User does not have an active channel")
    channel_id = user.channel_id
    tags = session.exec(select(Tag).where(Tag.channel_id == channel_id)).all()
    return tags

@router.get("/{id}", response_model=Tag)
def get_tag(
    id: int, 
    session: Session = Depends(get_session), 
    user = Depends(get_current_user)
):
    tag = session.get(Tag, id)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    if not user or not hasattr(user, 'channel_id') or tag.channel_id != user.channel_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this tag")
    return tag

@router.put("/{id}", response_model=Tag)
def update_tag(
    id: int, 
    tag_update: Tag, 
    session: Session = Depends(get_session), 
    user = Depends(get_current_user)
):
    tag = session.get(Tag, id)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    if not user or not hasattr(user, 'channel_id') or tag.channel_id != user.channel_id:
        raise HTTPException(status_code=403, detail="Not authorized to update this tag")
    update_data = tag_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(tag, key, value)
    session.add(tag)
    session.commit()
    session.refresh(tag)
    return tag

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tag(
    id: int, 
    session: Session = Depends(get_session), 
    user = Depends(get_current_user)
):
    tag = session.get(Tag, id)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    if not user or not hasattr(user, 'channel_id') or tag.channel_id != user.channel_id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this tag")
    session.delete(tag)
    session.commit()
    return None
