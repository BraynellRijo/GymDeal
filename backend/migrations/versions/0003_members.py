"""socios

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "members",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("gym_id", sa.Integer(), sa.ForeignKey("gyms.id"), nullable=False),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("search_name", sa.String(160), nullable=False),
        sa.Column("document", sa.String(30), nullable=False),
        sa.Column("document_key", sa.String(30), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("phone", sa.String(30), nullable=False),
        sa.Column("checkin_code", sa.String(8), nullable=False),
        # Vacía al crear: el socio queda "Sin membresía / Vencido" hasta su primer pago.
        sa.Column("membership_expires_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_members_gym_id", "members", ["gym_id"])
    # Documento único POR gimnasio (no en todo el SaaS) y código de check-in único por gimnasio.
    op.create_index("uq_members_gym_document", "members", ["gym_id", "document_key"], unique=True)
    op.create_index(
        "uq_members_gym_checkin_code", "members", ["gym_id", "checkin_code"], unique=True
    )


def downgrade() -> None:
    op.drop_table("members")
