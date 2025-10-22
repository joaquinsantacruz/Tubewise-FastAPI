from fastapi import APIRouter, HTTPException, Depends
from sqlmodel import Session, select
from src.db import get_session
from src.auth.utils import get_current_user
from src.roles.models import Role
from src.roles.enums import RoleEnum
from src.workspaceChannels.models import ChannelUser
from src.users.models import User

from src.middleware.permissions import validate_user_is_channel_manager

router = APIRouter()


@router.put("/change-role/{channel_user_id}")
def change_user_role(
    channel_user_id: int,
    new_role: RoleEnum,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    

    
    channel_user = session.exec(
        select(ChannelUser).where(ChannelUser.id == channel_user_id)
    ).first()
    
    validate_user_is_channel_manager(current_user.id, channel_user.channel_id)

    if not channel_user:
        raise HTTPException(status_code=404, detail="User not found in channel")

    role = session.exec(
        select(Role).where(Role.name == new_role)
    ).first()

    if not role:
        raise HTTPException(status_code=404, detail=f"Role '{new_role}' not found in roles table")

    channel_user.role_id = role.id
    session.add(channel_user)
    session.commit()
    session.refresh(channel_user)

    return {
        "message": f"Role changed to {new_role}",
        "channel_user_id": channel_user.id,
        "role": new_role
    }
