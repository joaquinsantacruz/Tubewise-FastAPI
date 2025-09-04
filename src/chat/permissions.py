from sqlmodel import Session, select
from src.workspaceChannels.models import ChannelUser


from sqlmodel import Session, select


from src.workspaceChannels.models import ChannelUser

from sqlmodel import Session, select


from src.workspaceChannels.models import ChannelUser




# Helper functions for access control
def check_user_channel_access(user_id: int, channel_id: int, session: Session) -> bool:
    """Check if a user has access to a specific channel."""
    stmt = select(ChannelUser).where(
        ChannelUser.user_id == user_id, 
        ChannelUser.channel_id == channel_id
    )
    return session.exec(stmt).first() is not None

