from fastapi import APIRouter, HTTPException, Depends
from sqlmodel import Session, select
from src.db import get_session
from src.auth.utils import get_current_user
from src.roles.models import Role
from src.roles.enums import RoleEnum
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel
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
    """Change a user's role in one channel and propagate across the workspace."""

    # 1️⃣ Obtener relación ChannelUser
    channel_user = session.exec(
        select(ChannelUser).where(ChannelUser.id == channel_user_id)
    ).first()

    if not channel_user:
        raise HTTPException(status_code=404, detail="User not found in channel")

    # 2️⃣ Validar permisos del usuario actual
    validate_user_is_channel_manager(current_user.id, channel_user.channel_id, session)

    # 3️⃣ Buscar el rol nuevo
    role = session.exec(select(Role).where(Role.name == new_role)).first()
    if not role:
        raise HTTPException(status_code=404, detail=f"Role '{new_role}' not found in roles table")

    # 4️⃣ Actualizar rol en el canal actual
    channel_user.role_id = role.id
    session.add(channel_user)
    session.commit()

    # 5️⃣ Obtener workspace del canal
    channel = session.get(WorkspaceChannel, channel_user.channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")

    workspace_id = channel.workspace_id

    # 6️⃣ Buscar todos los canales del mismo workspace
    workspace_channels = session.exec(
        select(WorkspaceChannel).where(WorkspaceChannel.workspace_id == workspace_id)
    ).all()

    # 7️⃣ Obtener roles para asignación rápida
    assistant_role = session.exec(select(Role).where(Role.name == RoleEnum.assistant_manager)).first()
    collaborator_role = session.exec(select(Role).where(Role.name == RoleEnum.collaborator)).first()

    # 8️⃣ Si se lo sube a assistant_manager → agregarlo a todos los canales
    if new_role == RoleEnum.assistant_manager:
        for ws_channel in workspace_channels:
            existing_relation = session.exec(
                select(ChannelUser).where(
                    (ChannelUser.channel_id == ws_channel.id)
                    & (ChannelUser.user_id == channel_user.user_id)
                )
            ).first()

            if existing_relation:
                existing_relation.role_id = assistant_role.id
            else:
                new_channel_user = ChannelUser(
                    channel_id=ws_channel.id,
                    user_id=channel_user.user_id,
                    role_id=assistant_role.id,
                )
                session.add(new_channel_user)

    # 9️⃣ Si se lo baja a collaborator → bajarlo en todos los canales
    elif new_role == RoleEnum.collaborator:
        all_user_channels = session.exec(
            select(ChannelUser)
            .join(WorkspaceChannel, WorkspaceChannel.id == ChannelUser.channel_id)
            .where(WorkspaceChannel.workspace_id == workspace_id)
            .where(ChannelUser.user_id == channel_user.user_id)
        ).all()

        for ch_user in all_user_channels:
            ch_user.role_id = collaborator_role.id
            session.add(ch_user)

    session.commit()

    return {
        "message": f"User role updated to '{new_role}' across workspace channels",
        "workspace_id": workspace_id,
        "user_id": channel_user.user_id,
        "new_role": new_role,
    }