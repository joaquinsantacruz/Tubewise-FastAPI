from fastapi import Depends, HTTPException
from sqlmodel import Session, select
from src.db import get_session
from src.users.models import User


def get_user_by_username(
    username: str,
    session: Session = Depends(get_session)
):
    user = session.exec(select(User).where(User.username == username)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user