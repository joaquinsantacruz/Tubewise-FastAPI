from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from typing import List
from src.db import get_session
from src.auth.utils import get_current_user
from src.users.models import User
from src.categories.models import Category, CategoryPublic

router = APIRouter()

@router.get("/{workspace_id}", response_model=List[CategoryPublic])
def get_categories_by_workspace(
    workspace_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    
    statement = select(Category).where(Category.workspace_id == workspace_id)
    results = session.exec(statement).all()

    if not results:
        raise HTTPException(status_code=404, detail="No categories found for this workspace")

    return results
