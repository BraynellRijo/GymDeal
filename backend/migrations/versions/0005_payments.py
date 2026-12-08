"""Planes, turnos y registro de cobros por gimnasio."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.create_unique_constraint("uq_users_gym_id_id", "users", ["gym_id", "id"])
    op.create_unique_constraint("uq_members_gym_id_id", "members", ["gym_id", "id"])
    op.create_table(
        "plans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("gym_id", sa.Integer(), sa.ForeignKey("gyms.id"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("name_key", sa.String(240), nullable=False),
        sa.Column("price", sa.Numeric(12, 2), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.UniqueConstraint("gym_id", "id"),
        sa.UniqueConstraint("gym_id", "name_key"),
        sa.CheckConstraint("price > 0", name="positive_price"),
    )
    op.create_index("ix_plans_gym_id", "plans", ["gym_id"])
    op.create_table(
        "shifts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("gym_id", sa.Integer(), sa.ForeignKey("gyms.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("opening_cash", sa.Numeric(12, 2), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("gym_id", "user_id", "id"),
        sa.ForeignKeyConstraint(["gym_id", "user_id"], ["users.gym_id", "users.id"]),
        sa.CheckConstraint("opening_cash >= 0", name="nonnegative_opening_cash"),
    )
    op.create_index("ix_shifts_gym_id", "shifts", ["gym_id"])
    op.create_index(
        "uq_shifts_open_user",
        "shifts",
        ["gym_id", "user_id"],
        unique=True,
        postgresql_where=sa.text("closed_at IS NULL"),
    )
    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("gym_id", sa.Integer(), sa.ForeignKey("gyms.id"), nullable=False),
        sa.Column("member_id", sa.Integer(), nullable=False),
        sa.Column("plan_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("shift_id", sa.Integer()),
        sa.Column("idempotency_key", sa.Uuid(), nullable=False),
        sa.Column("plan_name", sa.String(120), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("method", sa.String(20), nullable=False),
        sa.Column("reference", sa.String(50)),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("receipt_status", sa.String(12), nullable=False),
        sa.UniqueConstraint("gym_id", "idempotency_key"),
        sa.ForeignKeyConstraint(["gym_id", "user_id"], ["users.gym_id", "users.id"]),
        sa.ForeignKeyConstraint(["gym_id", "member_id"], ["members.gym_id", "members.id"]),
        sa.ForeignKeyConstraint(["gym_id", "plan_id"], ["plans.gym_id", "plans.id"]),
        sa.ForeignKeyConstraint(
            ["gym_id", "user_id", "shift_id"], ["shifts.gym_id", "shifts.user_id", "shifts.id"]
        ),
        sa.CheckConstraint("amount > 0", name="positive_amount"),
        sa.CheckConstraint("method IN ('EFECTIVO', 'TRANSFERENCIA')", name="method"),
        sa.CheckConstraint(
            "method = 'TRANSFERENCIA' OR reference IS NULL", name="reference_method"
        ),
        sa.CheckConstraint("status IN ('VALIDO', 'ANULADO')", name="status"),
        sa.CheckConstraint("receipt_status IN ('NO_ENVIADO', 'ENVIADO')", name="receipt_status"),
    )
    op.create_index("ix_payments_gym_id", "payments", ["gym_id"])
    op.create_index(
        "ix_payments_gym_member_paid", "payments", ["gym_id", "member_id", "paid_at", "id"]
    )


def downgrade():
    op.drop_table("payments")
    op.drop_table("shifts")
    op.drop_table("plans")
    op.drop_constraint("uq_members_gym_id_id", "members", type_="unique")
    op.drop_constraint("uq_users_gym_id_id", "users", type_="unique")
