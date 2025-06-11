from sqlmodel import select, Session
from src.workspaceChannels.models import WorkspaceChannel


def get_workspace_id_by_workspacechannel(
    channel_id: int,
    session: Session
) -> int:
    """
    Get the workspace_id for a given workspace channel ID.

    Args:
        channel_id: The ID of the workspace channel.
        session: The database session.

    Returns:
        The workspace_id.

    Raises:
        HTTPException: If the channel is not found.
    """
    statement = select(WorkspaceChannel).where(WorkspaceChannel.id == channel_id)
    channel = session.exec(statement).first()

    if not channel:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Channel not found")

    return channel.workspace_id
