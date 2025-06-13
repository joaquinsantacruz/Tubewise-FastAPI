from datetime import datetime, timezone
from typing import List, Optional
from sqlmodel import Field, SQLModel, Relationship, select, Session
from sqlalchemy.sql import Select
from src.categories.models import Category, IdeaCategory, CategoryCreate
from src.ideas.models import Idea


def apply_category_filter(
    statement: Select,
    category_ids: Optional[List[int]]
) -> Select:
    """
    Modifies the SELECT statement to join with idea_categories and filter by multiple category_ids.
    """
    if category_ids:
        statement = (
            statement
            .join(IdeaCategory, IdeaCategory.idea_id == Idea.id)
            .where(IdeaCategory.category_id.in_(category_ids))
        )
    return statement


def create_category(
    category_data: CategoryCreate,
    user_id: int,
    session: Session
) -> Category:
    """
    Create a new category.

    Args:
        category_data: Data required to create the category (name + workspace_id).
        user_id: ID of the user creating the category.
        session: SQLModel session.

    Returns:
        The created Category object.
    """
    new_category = Category(
        name=category_data.name,
        workspace_id=category_data.workspace_id,
        created_by=user_id,
    )
    session.add(new_category)
    session.commit()
    session.refresh(new_category)
    return new_category



def add_or_create_category_to_idea(
    idea_id: int,
    category_name: str,
    workspace_id: int,
    user_id: int,
    session: Session
) -> IdeaCategory:
    """
    Add a category to an idea. If the category does not exist in the workspace, it is created.
    Also ensures the relation between idea and category is unique.

    Args:
        idea_id: ID of the idea.
        category_name: Name of the category to add/create.
        workspace_id: Workspace where the category should belong.
        user_id: The user adding the category (used for 'created_by').
        session: Database session.

    Returns:
        The created or existing IdeaCategory relation.
    """
    # 1. Buscar o crear la categoría
    statement = select(Category).where(
        Category.name == category_name,
        Category.workspace_id == workspace_id
    )
    category = session.exec(statement).first()

    if not category:
        category = Category(
            name=category_name,
            workspace_id=workspace_id,
            created_by=user_id
        )
        session.add(category)
        session.commit()
        session.refresh(category)

    # 2. Verificar si ya existe la relación idea-categoría
    existing_link = session.exec(
        select(IdeaCategory).where(
            IdeaCategory.idea_id == idea_id,
            IdeaCategory.category_id == category.id
        )
    ).first()

    if existing_link:
        return existing_link

    # 3. Crear relación idea-categoría
    new_link = IdeaCategory(
        idea_id=idea_id,
        category_id=category.id
    )
    session.add(new_link)
    session.commit()
    session.refresh(new_link)

    return new_link


def remove_all_categories_from_idea(
    idea_id: int,
    session: Session
) -> None:
    """
    Remove all category links from a given idea.

    Args:
        idea_id: ID of the idea.
        session: SQLModel session.

    Returns:
        None
    """
    
    stmt = select(IdeaCategory).where(IdeaCategory.idea_id == idea_id)
    idea_categories = session.exec(stmt).all()
    
    for link in idea_categories:
        session.delete(link)
    
    session.commit()
    