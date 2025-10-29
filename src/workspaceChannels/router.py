import json
import os
from collections import defaultdict
from typing import List

import googleapiclient.discovery
from fastapi import APIRouter, Depends, HTTPException, Query, status
from google_auth_oauthlib.flow import Flow
from sqlmodel import Session, select

from src.auth.utils import get_current_user
from src.db import get_session
from src.roles.models import Role
from src.users.models import User
from src.users.schemas import UserWithRole
from src.workspaceChannels.models import ChannelUser, WorkspaceChannel
from src.workspaceChannels.schemas import (WorkspaceChannelCreate,
                                          WorkspaceChannelPublic,
                                          WorkspaceChannelUpdate,
                                          YoutubeRedirectResponse)
from src.workspaceChannels.utils import (create_default_project_template,
                                         unassign_user_tasks_from_channel)
from src.workspaces.models import Workspace
from src.workspaces.schemas import WorkspaceWithChannels
from src.middleware.permissions import validate_user_is_channel_manager, validate_user_channel_access


router = APIRouter()


@router.get("/{channel_id}", response_model=WorkspaceChannelPublic, status_code=status.HTTP_200_OK)
def get_channel(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get information about a specific channel.

    @route GET /{channel_id}
    @param {int} channel_id - ID of the channel to retrieve.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {WorkspaceChannelPublic} - Channel information.
    @throws {404} - If the channel is not found.
    @throws {403} - If the user is not a member of the channel.
    
    """
    channel = session.get(WorkspaceChannel, channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="WorkspaceChannel not found")
    
    query = select(ChannelUser).where(
        (ChannelUser.channel_id == channel_id) & 
        (ChannelUser.user_id == current_user.id)
    )
    user_member = session.exec(query).first()
    if not user_member:
        raise HTTPException(status_code=403, detail="You do not have access to this channel")
    
    return channel


@router.get("/all/user", response_model=List[WorkspaceWithChannels], status_code=status.HTTP_200_OK)
def get_workspace_channels_user_joined(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get all workspace channels the current user has joined, grouped by workspace.

    @route GET /all/user
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {dict} - Dictionary of workspaces with their channels.
    """
    stmt = (
        select(ChannelUser, WorkspaceChannel, Role.name)
        .join(WorkspaceChannel, WorkspaceChannel.id == ChannelUser.channel_id)
        .join(Role, Role.id == ChannelUser.role_id)
        .where(ChannelUser.user_id == current_user.id)
    )
    results = session.exec(stmt).all()
    if not results:
        return []

    # 2️⃣ Agrupar por workspace
    workspaces_channels = defaultdict(list)
    workspace_ids = set()
    
    for channel_user, channel, role_name in results:
        workspaces_channels[channel.workspace_id].append({
            "id": channel.id,
            "channel_name": channel.channel_name,
            "logo": channel.logo,
            "role": role_name, 
        })
        workspace_ids.add(channel.workspace_id)
        
    # 3️⃣ Obtener datos de workspaces
    stmt = select(Workspace).where(Workspace.id.in_(workspace_ids))
    workspaces = session.exec(stmt).all()

    # 4️⃣ Formar la respuesta final
    return [
        {
            "id": workspace.id,
            "name": workspace.name,
            "owner_id": workspace.owner_id,
            "channels": workspaces_channels[workspace.id],
        }
        for workspace in workspaces
    ]


@router.patch("/{channel_id}", response_model=WorkspaceChannelPublic, status_code=status.HTTP_200_OK)
def update_channel(
    channel_id: int,
    channel: WorkspaceChannelUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Update channel information. Only the channel manager can update it.

    @route PATCH /{channel_id}
    @param {int} channel_id - ID of the channel to update.
    @param {WorkspaceChannelUpdate} channel - Fields to update.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {WorkspaceChannelPublic} - Updated channel information.
    @throws {404} - If the channel is not found.
    @throws {403} - If the user is not the channel manager of the channel.
    """
    # Check if the channel exists
    db_channel = session.get(WorkspaceChannel, channel_id)
    if not db_channel:
        raise HTTPException(status_code=404, detail="WorkspaceChannel not found")
    

    # Check if the user is the channel manager of the channel
    validate_user_is_channel_manager(current_user.id, channel_id, session)

    # Update the channel with non-null fields
    channel_data = channel.model_dump(exclude_unset=True)
    db_channel.sqlmodel_update(channel_data)
    session.add(db_channel)
    session.commit()
    session.refresh(db_channel)
    
    return db_channel


@router.delete("/{channel_id}", response_model=None, status_code=status.HTTP_204_NO_CONTENT)
def delete_channel(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Delete a channel. Only the channel manager can delete it.

    @route DELETE /{channel_id}
    @param {int} channel_id - ID of the channel to delete.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {None}
    @throws {404} - If the channel is not found.
    @throws {403} - If the user is not the channel manager of the channel.
    """

    # Check if the channel exists
    db_channel = session.get(WorkspaceChannel, channel_id)
    if db_channel is None:
        raise HTTPException(status_code=404, detail="WorkspaceChannel not found")
    
    # Check if the user is the channel manager of the channel
    validate_user_is_channel_manager(current_user.id, channel_id, session)

    
    try:
        # Delete user-channel relationships first (due to foreign key constraint)
        user_channel_query = select(ChannelUser).where(ChannelUser.channel_id == channel_id)
        user_channel_records = session.exec(user_channel_query).all()
        for record in user_channel_records:
            session.delete(record)
        
        # Now delete the channel
        session.delete(db_channel)
        session.commit()
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail="Error deleting channel: " + str(e))

    return None


@router.delete("/{channel_id}/users/{user_id}", response_model=None, status_code=status.HTTP_204_NO_CONTENT)
def remove_user_from_channel(
    channel_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Remove a user from a channel. Users can remove themselves (except workspace creators who are channel managers),
    or the creator can remove other users. Channel managers can only be removed by workspace creators.
    
    When a user is removed from a channel, any tasks assigned to them in projects belonging to that channel
    will be automatically unassigned.

    @route DELETE /{channel_id}/users/{user_id}
    @param {int} channel_id - ID of the channel.
    @param {int} user_id - ID of the user to remove.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {None}
    @throws {404} - If the channel or user is not found.
    @throws {403} - If the user lacks permission or attempts to remove the creator.
    """
    # Check if the channel exists
    db_channel = session.get(WorkspaceChannel, channel_id)
    if not db_channel:
        raise HTTPException(status_code=404, detail="WorkspaceChannel not found")
    
    # Check if the user to be removed exists in the channel
    query = select(ChannelUser).where(
        (ChannelUser.channel_id == channel_id) & 
        (ChannelUser.user_id == user_id)
    )
    user_to_remove = session.exec(query).first()
    if not user_to_remove:
        raise HTTPException(status_code=404, detail="User not found in the channel")
    
    # Get the channel manager role ID
    channel_manager_role_id = session.exec(
        select(Role.id).where(Role.name == "channel_manager")
    ).first()
    
    # Get the workspace to check ownership
    workspace = session.get(Workspace, db_channel.workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Check permissions: self-removal or having appropriate permissions
    is_self = current_user.id == user_id
    is_workspace_creator = workspace.owner_id == current_user.id
    
    if is_self:
        # Only workspace creators who are channel managers cannot remove themselves
        if user_to_remove.role_id == channel_manager_role_id and is_workspace_creator:
            raise HTTPException(status_code=403, detail="Workspace creators who are channel managers cannot remove themselves")
    else:
        # Check if the current user is channel manager
        validate_user_is_channel_manager(current_user.id, channel_id, session)

        
        # If trying to remove another channel manager, only workspace creator can do it
        if user_to_remove.role_id == channel_manager_role_id:
            if not is_workspace_creator:
                raise HTTPException(status_code=403, detail="Only the workspace creator can remove channel managers")
    
    unassign_user_tasks_from_channel(user_id, channel_id, session)
    
    # Remove the user from the channel
    session.delete(user_to_remove)
    session.commit()
    
    return None


@router.get(
    "/{channel_id}/users",
    response_model=List[UserWithRole],
    status_code=status.HTTP_200_OK,
)
def get_channel_users(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    Get all users of a channel.

    @route GET /{channel_id}/users
    @param {int} channel_id - ID of the channel.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {List[UserWithRole]} - List of users and their roles in the channel.
    @throws {404} - If the channel is not found.
    @throws {403} - If the user does not have access to the channel.
    """

    # 1️⃣ Check if the channel exists
    db_channel = session.get(WorkspaceChannel, channel_id)
    if not db_channel:
        raise HTTPException(status_code=404, detail="WorkspaceChannel not found")

    # 2️⃣ Verify that the current user has access to this channel
    validate_user_channel_access(current_user.id, channel_id, session)

    # 3️⃣ Query all users + their roles in the channel
    query = (
        select(
            User,
            Role.name,
            ChannelUser.id.label("channel_user_id")
        )
        .join(ChannelUser, User.id == ChannelUser.user_id)
        .join(Role, ChannelUser.role_id == Role.id)
        .where(ChannelUser.channel_id == channel_id)
    )

    result = session.exec(query).all()

    # 4️⃣ Map to response model
    return [
        UserWithRole(
            id=user.id,
            name=user.name,
            email=user.email,
            profile_picture=user.profile_picture,
            role=role_name,
            channel_user_id=channel_user_id,
        )
        for user, role_name, channel_user_id in result
    ]

@router.post("/create", response_model=WorkspaceChannelPublic, status_code=status.HTTP_201_CREATED)
def create_channel(
    channel: WorkspaceChannelCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Create a new channel. Only workspace owners can create channels.
    The creator is automatically added as a member.

    @route POST /create
    @param {WorkspaceChannelCreate} channel - Channel creation data.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {WorkspaceChannelPublic} - Newly created channel.
    @throws {404} - If the workspace is not found.
    @throws {403} - If the user is not the owner of the workspace.
    """
    # Check if the workspace exists
    workspace = session.get(Workspace, channel.workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Check if the current user is the owner of the workspace
    if workspace.owner_id != current_user.id:
        raise HTTPException(
            status_code=403, 
            detail="Only workspace owners can create channels"
        )
    
    new_channel = WorkspaceChannel(**channel.model_dump()) 
    # Add the channel to the database
    session.add(new_channel)
    session.flush()
    session.refresh(new_channel)
    
    # Add the creator as a member of the channel
    channel_user = ChannelUser(channel_id=new_channel.id, user_id=current_user.id, role_id=1)
    session.add(channel_user)
    
    # Create the default project template for the new channel
    create_default_project_template(new_channel.id, current_user.id, session)

    session.commit()
    session.refresh(new_channel)
    
    return new_channel


SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "openid"
]
REDIRECT_URI = os.getenv("FRONTEND_URL") + "/workspace-channels/link-youtube-channel/callback"
CLIENT_CONFIG = {
    "web": {
        "client_id": os.getenv("GOOGLE_CLIENT_ID"),
        "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"),
        "auth_uri":     "https://accounts.google.com/o/oauth2/auth",
        "token_uri":    "https://oauth2.googleapis.com/token",
        "redirect_uris":[REDIRECT_URI],
    }
}

REDIRECT_URI_RELINK = os.getenv("FRONTEND_URL") + "/workspace-channels/relink-youtube-channel/callback"

CLIENT_CONFIG2 = {
    "web": {
        "client_id": os.getenv("GOOGLE_CLIENT_ID"),
        "client_secret": os.getenv("GOOGLE_CLIENT_SECRET"),
        "auth_uri":     "https://accounts.google.com/o/oauth2/auth",
        "token_uri":    "https://oauth2.googleapis.com/token",
        "redirect_uris":[REDIRECT_URI_RELINK],
    }
}


@router.get("/link-youtube-channel/redirect", response_model=YoutubeRedirectResponse, status_code=status.HTTP_200_OK)
def link_youtube_channel(
    workspace_id: int = Query(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    workspace = session.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    if workspace.owner_id != current_user.id:
        raise HTTPException(
            status_code=403, 
            detail="Only workspace owners can link YouTube channels"
        )
    
    flow = Flow.from_client_config(
        client_config=CLIENT_CONFIG,
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI
    )

    state = json.dumps({
        "workspace_id": workspace_id,
    })

    auth_url, _ = flow.authorization_url(
        access_type="offline", 
        include_granted_scopes="true",
        prompt="consent",    
        state=state,
    )


    return YoutubeRedirectResponse(url=auth_url)


@router.get("/relink-youtube-channel/redirect", response_model=YoutubeRedirectResponse, status_code=status.HTTP_200_OK)
def relink_youtube_channel(
    channel_id: int = Query(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Start re-link flow for an existing YouTube channel to refresh Google tokens.
    """
    channel = session.get(WorkspaceChannel, channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    
    
    # Solo el owner del workspace o el channel manager puede re-linkear
    workspace = session.get(Workspace, channel.workspace_id)
    if workspace.owner_id != current_user.id:
        raise HTTPException(403, "Only workspace owners can re-link channels")

    flow = Flow.from_client_config(
        client_config=CLIENT_CONFIG,
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI_RELINK 
    )

    state = json.dumps({
        "workspace_id": workspace.id,
        "channel_id": channel.id
    })

    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",  
        state=state,
    )

    return YoutubeRedirectResponse(url=auth_url)



@router.get("/link-youtube-channel/callback", response_model=WorkspaceChannelPublic, status_code=status.HTTP_201_CREATED)
def youtube_channel_callback(
    code: str,
    state: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Callback endpoint for YouTube channel linking.
    @route GET /link-youtube-channel/callback
    @param {str} code - Authorization code from Google.
    @param {str} state - State parameter containing workspace ID.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {RedirectResponse} - Redirects to the workspace channels page.
    """
    
    try:
        info = json.loads(state)
        workspace_id = info["workspace_id"]
    except:
        raise HTTPException(400, "State inválido")

    flow = Flow.from_client_config(
        client_config=CLIENT_CONFIG,
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI
    )
    flow.fetch_token(code=code)
    creds = flow.credentials

    youtube = googleapiclient.discovery.build("youtube", "v3", credentials=creds)
    resp = youtube.channels().list(part="snippet", mine=True).execute()

    items = resp.get("items", [])
    if not items:
        raise HTTPException(400, "No YouTube channel found for the authenticated user.")
    selected = items[0]  

    snippet = selected["snippet"]
    yc_id = selected["id"]
    name = snippet["title"]
    logo = snippet["thumbnails"]["default"]["url"]

    exists = session.exec(
    select(WorkspaceChannel).where(
        WorkspaceChannel.workspace_id == workspace_id,
        WorkspaceChannel.youtube_channel_id == yc_id
    )
    ).first()
    creds = flow.credentials
    if not exists:
        workspace_channel = WorkspaceChannel(
            workspace_id=workspace_id,
            channel_name=name,
            youtube_channel_id=yc_id,
            logo=logo,
            google_acces_token=creds.token,
            google_refresh_token=creds.refresh_token,
            token_expiry=creds.expiry
        )
        
      
        session.add(workspace_channel)
        session.flush()
        session.refresh(workspace_channel)
        
        channel_user = ChannelUser(
            channel_id=workspace_channel.id,
            user_id=current_user.id,
            role_id=1
        )
        session.add(channel_user)
        
        # Create the default project template for the new channel
        create_default_project_template(workspace_channel.id, current_user.id, session)
        
        session.commit()
        session.refresh(workspace_channel)
        
        return workspace_channel
    else:
        return exists
    
@router.get("/relink-youtube-channel/callback", response_model=WorkspaceChannelPublic, status_code=status.HTTP_200_OK)
def relink_youtube_callback(
    code: str,
    state: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    try:
        info = json.loads(state)
        workspace_id = info["workspace_id"]
        channel_id = info["channel_id"]
    except Exception:
        raise HTTPException(400, "Invalid state")

    workspace_channel = session.get(WorkspaceChannel, channel_id)
    if not workspace_channel:
        raise HTTPException(404, "Channel not found")

    workspace = session.get(Workspace, workspace_id)
    if workspace.owner_id != current_user.id:
        raise HTTPException(403, "You are not allowed to re-link this channel")

    flow = Flow.from_client_config(
        client_config=CLIENT_CONFIG,
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI_RELINK
    )

    flow.fetch_token(code=code)
    creds = flow.credentials

    youtube = googleapiclient.discovery.build("youtube", "v3", credentials=creds)
    resp = youtube.channels().list(part="snippet", mine=True).execute()

    items = resp.get("items", [])
    if not items:
        raise HTTPException(400, "No YouTube channel found for the authenticated user.")
    selected = items[0]
    yc_id = selected["id"]

    # ⚠️ VALIDACIÓN CLAVE: debe ser el mismo canal
    if yc_id != workspace_channel.youtube_channel_id:
        raise HTTPException(
            status_code=400,
            detail="You must select the same YouTube channel to re-link."
        )

    # ✅ Si coincide, actualizamos los tokens
    workspace_channel.google_acces_token = creds.token
    workspace_channel.google_refresh_token = creds.refresh_token or workspace_channel.google_refresh_token
    workspace_channel.token_expiry = creds.expiry

    session.add(workspace_channel)
    session.commit()
    session.refresh(workspace_channel)

    return workspace_channel



@router.get("/{channel_id}/user-role", response_model=Role, status_code=status.HTTP_200_OK)
def get_channel_user_role(
    channel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """
    Get the role of the current user in a specific channel.

    @route GET /{channel_id}/user-role
    @param {int} channel_id - ID of the channel.
    @param {User} current_user - Authenticated user.
    @param {Session} session - Database session.
    @returns {Role} - Role of the user in the channel.
    @throws {404} - If the channel is not found or if the user is not a member of the channel.
    """
    query = select(ChannelUser).where(
        (ChannelUser.channel_id == channel_id) & 
        (ChannelUser.user_id == current_user.id)
    )
    
    user_channel = session.exec(query).first()
    
    if not user_channel:
        raise HTTPException(status_code=404, detail="You are not a member of this channel")
    
    role = session.get(Role, user_channel.role_id)
    
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    
    return role