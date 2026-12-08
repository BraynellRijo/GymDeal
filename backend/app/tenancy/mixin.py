from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, declared_attr, mapped_column


class TenantMixin:
    """Toda tabla que pertenece a un gimnasio hereda esto: así recibe `gym_id` y el filtro
    automático.
    """

    @declared_attr
    def gym_id(cls) -> Mapped[int]:
        return mapped_column(ForeignKey("gyms.id"), index=True, nullable=False)
