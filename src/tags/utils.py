from sqlmodel import Session, select
from fastapi import HTTPException, status
from src.tags.models import Tag, TagUpdate
from src.channels.models import ChannelUser

def check_user_channel_access(user_id: int, channel_id: int, session: Session) -> bool:
    stmt = select(ChannelUser).where(ChannelUser.user_id == user_id, ChannelUser.channel_id == channel_id)
    return session.exec(stmt).first() is not None

def validate_user_channel_access(user_id: int, channel_id: int, session: Session) -> None:
    if not check_user_channel_access(user_id, channel_id, session):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User does not have access to this channel")

def get_tag_with_validation(tag_id: int, user_id: int, session: Session) -> Tag:
    """
    Get a tag by ID with validation that the user has access to it.
    
    Args:
        tag_id: The ID of the tag
        user_id: The ID of the user requesting the tag
        session: Database session
        
    Returns:
        Tag: The tag object
        
    Raises:
        HTTPException: If tag not found or user doesn't have access
    """
    tag = session.get(Tag, tag_id)

    if not tag:
        raise HTTPException(
            status_code=404, 
            detail="Tag not found"
        )
    
    validate_user_channel_access(user_id, tag.channel_id, session)

    return tag

def get_tags_for_channel(channel_id: int, user_id: int, session: Session) -> list[Tag]:
    """
    Get all tags for a specific channel with user access validation.

    Args:
        channel_id: The ID of the channel
        user_id: The ID of the user requesting the tags
        session: Database session

    Returns:
        list[Tag]: List of tags in the channel
    
    Raises:
        HTTPException: If user doesn't have access to the channel
    """
    validate_user_channel_access(user_id, channel_id, session)
    statement = select(Tag).where(Tag.channel_id == channel_id)
    tags = session.exec(statement).all()
    return list(tags)

def update_tag_with_validation(
    tag_id: int, 
    tag_data: dict, 
    user_id: int, 
    session: Session
) -> Tag:
    """
    Update a tag with validation

    Args:
        tag_id: The ID of the tag to update
        update_data: Dictionary containing the fields to update
        user_id: The ID of the user performing the update
        session: Database session

    Returns:
        Tag: The updated tag

    Raises:
        HTTPException: If tag not found or user doesn't have permission
    """
    tag_db = get_tag_with_validation(tag_id, user_id, session)

    tag_db.sqlmodel_update(tag_data)

    session.add(tag_db)
    session.commit()
    session.refresh(tag_db)
    return tag_db