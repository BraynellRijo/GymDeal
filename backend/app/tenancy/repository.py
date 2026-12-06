from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import not_found

T = TypeVar("T")


class TenantRepository(Generic[T]):
    """Base para los repositorios de cada módulo. Úsala con una sesión de `tenant_db`:

        class MemberRepo(TenantRepository[Member]):
            model = Member

    El filtro por gimnasio ya lo aplica la sesión; esta clase solo evita repetir el CRUD básico.
    """

    model: type[T]

    def __init__(self, db: Session):
        self.db = db

    def get(self, id_: int) -> T | None:
        return self.db.get(self.model, id_)

    def get_or_404(self, id_: int) -> T:
        obj = self.get(id_)
        if obj is None:
            raise not_found()
        return obj

    def list(self, *where) -> list[T]:
        return list(self.db.scalars(select(self.model).where(*where)))

    def add(self, obj: T) -> T:
        self.db.add(obj)
        self.db.flush()
        return obj