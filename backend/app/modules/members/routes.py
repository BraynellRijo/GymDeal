from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.modules.members import service
from app.modules.members.models import Member
from app.modules.members.schemas import MemberIn, MemberList, MemberOut
from app.tenancy.deps import tenant_db
from app.tenancy.repository import TenantRepository

# Dueño y Recepción pueden registrar y consultar socios (HU-04). Todo va filtrado por gimnasio (tenant_db).
router = APIRouter(prefix="/members", tags=["members"])


class MemberRepo(TenantRepository[Member]):
    model = Member


@router.post("", response_model=MemberOut, status_code=201)
def create_member(data: MemberIn, db: Session = Depends(tenant_db)):
    return service.to_out(service.create_member(db, data))


@router.get("", response_model=MemberList)
def list_members(
    q: str | None = Query(None, max_length=100),
    status: Literal["VERDE", "AMARILLO", "ROJO"] | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(tenant_db),
):
    return service.search_members(db, q=q, status=status, limit=limit, offset=offset)


@router.get("/{member_id}", response_model=MemberOut)
def get_member(member_id: int, db: Session = Depends(tenant_db)):
    return service.to_out(MemberRepo(db).get_or_404(member_id))  # otro gimnasio -> 404