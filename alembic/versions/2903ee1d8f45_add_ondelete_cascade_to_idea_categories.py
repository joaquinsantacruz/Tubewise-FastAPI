"""add ondelete cascade to idea_categories

Revision ID: 2903ee1d8f45
Revises: ce4d5db50300
Create Date: 2025-08-26 13:30:13.941672
"""
from typing import Sequence, Union
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '2903ee1d8f45'
down_revision: Union[str, None] = 'ce4d5db50300'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Eliminar la constraint vieja
    op.drop_constraint(
        'idea_categories_idea_id_fkey',
        'idea_categories',
        type_='foreignkey'
    )

    # 2. Crear la nueva con ON DELETE CASCADE
    op.create_foreign_key(
        'idea_categories_idea_id_fkey',
        'idea_categories',   # tabla actual
        'ideas',             # tabla referenciada
        ['idea_id'],         # columna actual
        ['id'],              # columna referenciada
        ondelete='CASCADE'
    )


def downgrade() -> None:
    # 1. Eliminar la constraint con cascade
    op.drop_constraint(
        'idea_categories_idea_id_fkey',
        'idea_categories',
        type_='foreignkey'
    )

    # 2. Crear nuevamente sin ON DELETE CASCADE
    op.create_foreign_key(
        'idea_categories_idea_id_fkey',
        'idea_categories',
        'ideas',
        ['idea_id'],
        ['id']
    )
