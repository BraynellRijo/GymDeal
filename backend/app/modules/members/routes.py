from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.dependencies import tenant_db
from app.core.errors import not_found
from app.core.normalize import document_key
from app.modules.members import service
from app.modules.members.models import Member
from app.modules.members.schemas import MemberIn, MemberList, MemberOut

# Dueño y Recepción pueden registrar y consultar socios. Todo va filtrado por gimnasio (tenant_db).
router = APIRouter(prefix="/members", tags=["members"])


@router.post("", response_model=MemberOut, status_code=201)
def create_member(data: MemberIn, db: Annotated[Session, Depends(tenant_db)]):
    return service.to_out(service.create_member(db, data))


@router.get("", response_model=MemberList)
def list_members(
    db: Annotated[Session, Depends(tenant_db)],
    q: str | None = Query(None, max_length=100),
    status: Literal["VERDE", "AMARILLO", "ROJO"] | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    return service.search_members(db, q=q, status=status, limit=limit, offset=offset)


@router.get("/access", response_model=MemberOut)
def lookup_access(db: Annotated[Session, Depends(tenant_db)], code: str = Query(max_length=30)):
    value = code.strip()
    if value:
        row = db.execute(
            select(Member, service.latest_plan_name())
            .where(
                or_(
                    Member.checkin_code == value.upper(), Member.document_key == document_key(value)
                )
            )
            .order_by((Member.checkin_code == value.upper()).desc())
            .limit(1)
        ).first()
        if row is not None:
            return service.to_out(*row)
    raise not_found("Socio no encontrado.")


@router.get("/{member_id}", response_model=MemberOut)
def get_member(member_id: int, db: Annotated[Session, Depends(tenant_db)]):
    row = db.execute(
        select(Member, service.latest_plan_name()).where(Member.id == member_id)
    ).first()
    if row is None:
        raise not_found()
    return service.to_out(*row)
