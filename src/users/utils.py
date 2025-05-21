from fastapi import Depends, HTTPException
from sqlmodel import Session, select
from src.db import get_session
from src.users.models import User
import secrets


def get_user_by_username(
    username: str,
    session: Session = Depends(get_session)
):
    user = session.exec(select(User).where(User.email == username)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

def get_user_by_email(
    email: str,
    session: Session = Depends(get_session)
):
    user = session.exec(select(User).where(User.email == email)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

def get_user_by_email_or_create(
    email: str,
    name: str = None,
    profile_picture: str = None,
    session: Session = Depends(get_session)
):
    from src.auth.utils import hash_password
    
    user = session.exec(select(User).where(User.email == email)).first()
    if not user:
        user = User(
            email=email,
            name=name,
            profile_picture=profile_picture,
            hashed_password=hash_password(secrets.token_urlsafe(16))
        )
        session.add(user)
        session.commit()
        session.refresh(user)
    return user