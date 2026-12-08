from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import current_user, require_role, tenant_db
from app.core.auth import CurrentUser
from app.core.db import get_db
from app.modules.identity import staff
from app.modules.identity.models import ROLE_OWNER, User
from app.modules.identity.schemas import (
    ActiveIn,
    ChangePasswordIn,
    MessageOut,
    ReceptionistIn,
    StaffOut,
)

router = APIRouter(tags=["staff"])
Owner = Annotated[CurrentUser, Depends(require_role(ROLE_OWNER))]
Database = Annotated[Session, Depends(tenant_db)]


@router.get("/staff", response_model=list[StaffOut])
def list_staff(owner: Owner, db: Database):
    return staff.list_staff(db, int(owner.gym_id))


@router.post("/staff", response_model=StaffOut, status_code=201)
def create_staff(data: ReceptionistIn, owner: Owner, db: Database):
    return staff.create_staff(db, int(owner.gym_id), data)


@router.patch("/staff/{user_id}/active", response_model=StaffOut)
def set_active(user_id: int, data: ActiveIn, owner: Owner, db: Database):
    return staff.set_active(db, int(owner.gym_id), user_id, data.active)


@router.post("/auth/change-password", response_model=MessageOut)
def change_password(
    data: ChangePasswordIn,
    user: Annotated[User, Depends(current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    staff.change_password(db, user, data.current_password, data.password)
    return MessageOut(message="Contraseña actualizada. Inicia sesión de nuevo.")
