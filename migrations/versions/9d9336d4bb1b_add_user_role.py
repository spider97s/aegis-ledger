"""add user role

Revision ID: 9d9336d4bb1b
Revises: 7a83c194a10f
Create Date: 2026-12-05 02:33:23.110739

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "9d9336d4bb1b"
down_revision: Union[str, Sequence[str], None] = "7a83c194a10f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

user_role_enum = postgresql.ENUM(
    "USER",
    "ADMIN",
    name="userrole",
    create_type=False,
)


def upgrade():
    # Cria o tipo ENUM no PostgreSQL
    user_role_enum.create(op.get_bind(), checkfirst=True)

    # Adiciona a coluna role
    op.add_column(
        "users",
        sa.Column(
            "role",
            user_role_enum,
            nullable=False,
            server_default="USER",
        ),
    )


def downgrade():
    op.drop_column("users", "role")

    # Remove o tipo ENUM
    user_role_enum.drop(op.get_bind(), checkfirst=True)
