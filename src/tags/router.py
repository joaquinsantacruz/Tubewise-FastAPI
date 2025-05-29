from turtle import update
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from sqlmodel import Session, select
from src.db import get_session
from src.tags.models import Tag, TagCreate, TagUpdate
from src.auth.utils import get_current_user
from src.tags.utils import get_tag_with_validation, get_tags_for_channel, update_tag_with_validation, validate_user_channel_access
from src.users.models import User

router = APIRouter()

@router.post("/", response_model=Tag, status_code=status.HTTP_201_CREATED)
def create_tag(
    tag: TagCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    validate_user_channel_access(current_user.id, tag.channel_id, session)
    existing = session.exec(select(Tag).where(Tag.name == tag.name, Tag.channel_id == tag.channel_id)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Tag with this name already exists in this channel")
    
    db_tag = Tag.model_validate(tag)
    session.add(db_tag)
    session.commit()
    session.refresh(db_tag)
    
    return db_tag

@router.get("/{tag_id}", response_model=Tag)
def get_tag(
    tag_id: int, 
    session: Session = Depends(get_session), 
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific tag by ID.
    User must have access to the channel containing the tag.
    """
    return get_tag_with_validation(tag_id, current_user.id, session)

@router.put("/{tag_id}", response_model=Tag)
def update_tag(
    tag_id: int, 
    tag_update: TagUpdate, 
    session: Session = Depends(get_session), 
    current_user: User = Depends(get_current_user)
):
    """
    Update an existing tag.
    User must have access to the channel containing the tag.
    """

    tag_data = tag_update.model_dump(exclude_unset=True)

    updated_tag = update_tag_with_validation(
        tag_id=tag_id,
        tag_data=tag_data,
        user_id=current_user.id,
        session=session
    )

    return updated_tag

@router.get("/channel/{channel_id}", response_model=List[Tag])
def get_channel_tags(
    channel_id: int,
    current_user = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all tags for a specific channel.
    User must have access to the channel.
    """
    tags = get_tags_for_channel(channel_id, current_user.id, session)
    return tags

@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tag(
    tag_id: int, 
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Delete a specific tag by ID.
    User must have access to the channel containing the tag.
    """
    tag = get_tag_with_validation(tag_id, current_user.id, session)

    session.delete(tag)
    session.commit()
    
    return None
