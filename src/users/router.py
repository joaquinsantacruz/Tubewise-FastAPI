from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session, select
from typing import List
from src.db import get_session
from src.users.models import User, UserPublic, UserUpdate
from src.auth.utils import get_current_user
from typing import List
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="users/login")

@router.get("/me", response_model=UserPublic)
def get_current_user_profile(user_email: str = Depends(get_current_user), session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == user_email)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/me", response_model=UserPublic)
def update_user(
    user_update: UserUpdate,
    user_email: str = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    user = session.exec(select(User).where(User.email == user_email)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user_data = user_update.dict(exclude_unset=True)
    for key, value in user_data.items():
        setattr(user, key, value)
    
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserPublic)
def get_user(user_id: int, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.id == user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

from sqlmodel import select
from sqlalchemy import or_

@router.get("/name/{user_name}", response_model=List[UserPublic])
def get_users_by_name(user_name: str, session: Session = Depends(get_session)):
    users = session.exec(
        select(User).where(User.name.ilike(f"%{user_name}%"))
    ).all()

    if not users:
        raise HTTPException(status_code=404, detail="No users found with that name")
    
    return users


@router.get("/", response_model=List[UserPublic])
def list_users(
    skip: int = 0, 
    limit: int = 100, 
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
):
    # Verify the current user is an admin before allowing to list all users
    admin_user = session.exec(select(User).where(User.email == current_user)).first()
    if not admin_user or not admin_user.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view all users"
        )
    
    users = session.exec(select(User).offset(skip).limit(limit)).all()
    return users


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
):
    # Verify the current user is an admin before allowing to delete users
    admin_user = session.exec(select(User).where(User.email == current_user)).first()
    if not admin_user or not admin_user.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete users"
        )
    
    user = session.exec(select(User).where(User.id == user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    session.delete(user)
    session.commit()
    return None
