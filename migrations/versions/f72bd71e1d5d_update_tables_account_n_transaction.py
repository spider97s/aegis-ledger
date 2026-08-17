"""update tables Account n Transaction

Revision ID: f72bd71e1d5d
Revises: d3f64fbcff2c
Create Date: 2026-08-14 10:33:37.497297

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'f72bd71e1d5d'
down_revision: Union[str, Sequence[str], None] = 'd3f64fbcff2c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass