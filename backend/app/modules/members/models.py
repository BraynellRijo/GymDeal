from datetime import datetime

from sqlalchemy import DateTime, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin
from app.tenancy.mixin import TenantMixin


class Member(TenantMixin, CreatedAtMixin, Base):
    __tablename__ = "members"
    __table_args__ = (
        UniqueConstraint("gym_id", "id"),
        # Documento único por gimnasio (comparado sin espacios ni guiones) y código único por
        # gimnasio.
        Index("uq_members_gym_document", "gym_id", "document_key", unique=True),
        Index("uq_members_gym_checkin_code", "gym_id", "checkin_code", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    search_name: Mapped[str] = mapped_column(String(160))  # nombre sin acentos, en minúsculas
    document: Mapped[str] = mapped_column(String(30))  # como lo escribieron (se muestra así)
    document_key: Mapped[str] = mapped_column(String(30))  # normalizado (se compara así)
    email: Mapped[str] = mapped_column(String(254))
    phone: Mapped[str] = mapped_column(String(30))
    checkin_code: Mapped[str] = mapped_column(String(8))
    # Vence a las 23:59:59 (hora local) del último día. None = nunca ha pagado.
    membership_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
