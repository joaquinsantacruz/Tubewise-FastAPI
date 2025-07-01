from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from typing import List
from src.db import get_session
from src.auth.utils import get_current_user
from src.users.models import User
from src.categories.models import Category, CategoryPublic, CategoryCreateRequest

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


@router.post("/create", response_model=List[CategoryPublic])
def create_category(
    data: CategoryCreateRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    # Extraer datos del body
    workspace_id = data.workspace_id
    category_name = data.category_name

    # 1. Buscar si ya existe la categoría en el workspace
    statement = select(Category).where(
        Category.name == category_name,
        Category.workspace_id == workspace_id
    )
    existing_category = session.exec(statement).first()

    if existing_category:
        raise HTTPException(status_code=400, detail="Category already exists in this workspace.")

    # 2. Crear la nueva categoría
    new_category = Category(
        name=category_name,
        workspace_id=workspace_id,
        created_by=current_user.id
    )
    session.add(new_category)
    session.commit()
    session.refresh(new_category)

    # 3. Retornar todas las categorías del workspace
    all_categories = session.exec(
        select(Category).where(Category.workspace_id == workspace_id)
    ).all()

    return all_categories
