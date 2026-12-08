from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.tenancy.mixin import TenantMixin

PLAN_DURATION_DAYS = 30


class Plan(TenantMixin, Base):
    __tablename__ = "plans"
    __table_args__ = (
        UniqueConstraint("gym_id", "id"),
        UniqueConstraint("gym_id", "name_key"),
        CheckConstraint("price > 0", name="positive_price"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    name_key: Mapped[str] = mapped_column(String(240))
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    is_active: Mapped[bool] = mapped_column(default=True)


class Shift(TenantMixin, Base):
    __tablename__ = "shifts"
    __table_args__ = (
        UniqueConstraint("gym_id", "user_id", "id"),
        ForeignKeyConstraint(["gym_id", "user_id"], ["users.gym_id", "users.id"]),
        Index(
            "uq_shifts_open_user",
            "gym_id",
            "user_id",
            unique=True,
            postgresql_where=text("closed_at IS NULL"),
        ),
        CheckConstraint("opening_cash >= 0", name="nonnegative_opening_cash"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    opening_cash: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Payment(TenantMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("gym_id", "idempotency_key"),
        Index("ix_payments_gym_member_paid", "gym_id", "member_id", "paid_at", "id"),
        ForeignKeyConstraint(["gym_id", "user_id"], ["users.gym_id", "users.id"]),
        ForeignKeyConstraint(["gym_id", "member_id"], ["members.gym_id", "members.id"]),
        ForeignKeyConstraint(["gym_id", "plan_id"], ["plans.gym_id", "plans.id"]),
        ForeignKeyConstraint(
            ["gym_id", "user_id", "shift_id"], ["shifts.gym_id", "shifts.user_id", "shifts.id"]
        ),
        CheckConstraint("amount > 0", name="positive_amount"),
        CheckConstraint("method IN ('EFECTIVO', 'TRANSFERENCIA')", name="method"),
        CheckConstraint("method = 'TRANSFERENCIA' OR reference IS NULL", name="reference_method"),
        CheckConstraint("status IN ('VALIDO', 'ANULADO')", name="status"),
        CheckConstraint("receipt_status IN ('NO_ENVIADO', 'ENVIADO')", name="receipt_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int]
    plan_id: Mapped[int]
    user_id: Mapped[int]
    shift_id: Mapped[int | None]
    idempotency_key: Mapped[UUID]
    plan_name: Mapped[str] = mapped_column(String(120))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    method: Mapped[str] = mapped_column(String(20))
    reference: Mapped[str | None] = mapped_column(String(50))
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(10), default="VALIDO")
    receipt_status: Mapped[str] = mapped_column(String(12), default="NO_ENVIADO")
