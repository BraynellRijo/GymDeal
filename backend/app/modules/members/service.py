import secrets

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql.expression import ScalarSelect

from app.core.errors import conflict
from app.core.normalize import document_key, search_key
from app.modules.members.models import Member
from app.modules.members.schemas import MemberIn, MemberList, MemberOut
from app.modules.members.status import (
    AMARILLO,
    ROJO,
    VERDE,
    days_remaining,
    membership_status,
    status_bounds,
)
from app.modules.payments.models import Payment

# Sin 0/O ni 1/I/L: el código se dicta o se teclea en recepción y no debe confundirse.
_CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
_CODE_LENGTH = 6


def latest_plan_name() -> ScalarSelect:
    return (
        select(Payment.plan_name)
        .where(
            Payment.gym_id == Member.gym_id,
            Payment.member_id == Member.id,
            Payment.status == "VALIDO",
        )
        .order_by(Payment.paid_at.desc(), Payment.id.desc())
        .limit(1)
        .correlate(Member)
        .scalar_subquery()
    )


def to_out(m: Member, plan_name: str | None = None) -> MemberOut:
    return MemberOut(
        id=m.id,
        full_name=m.full_name,
        document=m.document,
        email=m.email,
        phone=m.phone,
        checkin_code=m.checkin_code,
        membership_expires_at=m.membership_expires_at,
        status=membership_status(m.membership_expires_at),
        days_remaining=days_remaining(m.membership_expires_at),
        plan_name=plan_name,
        created_at=m.created_at,
    )


def _new_code() -> str:
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(_CODE_LENGTH))


def create_member(db: Session, data: MemberIn) -> Member:
    """El gym_id lo pone la sesión (tenant_db). Genera un código hasta que no choque con
    otro del gimnasio.
    """
    key = document_key(data.document)
    existing = db.scalar(select(Member).where(Member.document_key == key))
    if existing:
        raise _duplicate(existing)
    for _ in range(10):
        member = Member(
            full_name=data.full_name,
            search_name=search_key(data.full_name),
            document=data.document,
            document_key=key,
            email=data.email,
            phone=data.phone,
            checkin_code=_new_code(),
        )
        try:
            with (
                db.begin_nested()
            ):  # si el código o el documento chocan, solo se deshace este intento
                db.add(member)
                db.flush()
        except IntegrityError:
            existing = db.scalar(select(Member).where(Member.document_key == key))
            if existing:  # dos altas simultáneas con el mismo documento
                raise _duplicate(existing) from None
            continue  # el código ya existía: se genera otro sin molestar al usuario
        db.commit()
        return member
    raise RuntimeError("No se pudo generar un código de check-in único")


def _duplicate(existing: Member):
    msg = "Ya existe un socio con este documento."
    return conflict(
        "MEMBER_DUPLICATE",
        msg,
        {"document": msg},
        {"existing": to_out(existing).model_dump(mode="json")},
    )


def search_members(
    db: Session, *, q: str | None, status: str | None, limit: int, offset: int
) -> MemberList:
    """Busca por nombre (sin acentos/mayúsculas), documento o código; filtra por estado del
    semáforo.
    """
    conds = []
    if q and q.strip():
        name_k, doc_k = search_key(q), document_key(q)
        parts = [
            Member.search_name.contains(name_k, autoescape=True),
            Member.checkin_code == q.strip().upper(),
        ]
        if doc_k:
            parts.append(Member.document_key.contains(doc_k, autoescape=True))
        conds.append(or_(*parts))
    if status:
        start, yellow_end = status_bounds()
        col = Member.membership_expires_at
        conds.append(
            {
                ROJO: or_(col.is_(None), col < start),
                AMARILLO: (col >= start) & (col < yellow_end),
                VERDE: col >= yellow_end,
            }[status]
        )
    total = db.scalar(select(func.count()).select_from(Member).where(*conds)) or 0
    rows = db.execute(
        select(Member, latest_plan_name())
        .where(*conds)
        .order_by(Member.search_name, Member.id)
        .limit(limit)
        .offset(offset)
    )
    return MemberList(items=[to_out(m, plan_name) for m, plan_name in rows], total=total)
