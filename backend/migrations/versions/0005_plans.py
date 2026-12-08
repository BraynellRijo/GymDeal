"""planes de membresia

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "plans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("gym_id", sa.Integer(), sa.ForeignKey("gyms.id"), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        # Nombre normalizado (sin mayusculas, acentos ni espacios extra)
        # para validar que no se repita.
        sa.Column("name_key", sa.String(80), nullable=False),
        # Precio en DOP. La duracion no se guarda: todos los planes duran 30 dias.
        sa.Column("price", sa.Numeric(12, 2), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("price > 0", name="price_positive"),
    )
    op.create_index("ix_plans_gym_id", "plans", ["gym_id"])
    # Nombre unico POR gimnasio: otro gimnasio si puede tener un plan con el mismo nombre.
    op.create_index("uq_plans_gym_name", "plans", ["gym_id", "name_key"], unique=True)


def downgrade() -> None:
    op.drop_table("plans")