from sqlalchemy import Table, select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser


class GymRepository:
    def __init__(self, session: Session, table: Table, user: CurrentUser):
        self._session = session
        self._table = table
        self._scope = table.c.gym_id == user.gym_id

    def list_rows(self):
        query = select(self._table).where(self._scope)
        return self._session.execute(query).mappings().all()
