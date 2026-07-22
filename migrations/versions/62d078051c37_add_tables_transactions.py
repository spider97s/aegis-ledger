"""add tables transactions

Revision ID: 62d078051c37
Revises: 261fff547247
Create Date: 2026-07-22 15:59:07.048105

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '62d078051c37'
down_revision: Union[str, Sequence[str], None] = '261fff547247'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
