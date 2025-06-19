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

@router.get("/me", response_model=UserPublic)
def get_current_user_profile(
    current_user: User = Depends(get_current_user),
):
    if not current_user:
        raise HTTPException(status_code=404, detail="User not found")
    return current_user


@router.put("/me", response_model=UserPublic)
def update_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if not current_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user_data = user_update.model_dump(exclude_unset=True)
    current_user.sqlmodel_update(user_data)
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    return current_user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Delete user - Users can only delete themselves"""
    # Check if the user is trying to delete themselves
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own account"
        )
    
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    session.delete(user)
    session.commit()
    return None


@router.get("/{user_id}", response_model=UserPublic)
def get_user(
    user_id: int,
    session: Session = Depends(get_session)
):
    """Get user by ID - For testing purposes"""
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
):
    """List all users - For testing purposes"""
    users = session.exec(select(User).offset(skip).limit(limit)).all()
    return users