from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import not_found
from app.tenancy.filter import TENANT_KEY, TenantViolation
from app.tenancy.mixin import TenantMixin


class GymRepository[T: TenantMixin]:
    """Acceso a entidades de una sesión vinculada a un gimnasio."""

    model: type[T]

    def __init__(self, db: Session):
        if not db.info.get(TENANT_KEY):
            raise TenantViolation("La sesión requiere un gimnasio.")
        self.db = db

    def get_or_404(self, entity_id: int) -> T:
        entity = self.db.scalar(select(self.model).filter_by(id=entity_id))
        if entity is None:
            raise not_found()
        return entity
