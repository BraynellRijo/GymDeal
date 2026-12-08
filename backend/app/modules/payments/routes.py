from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_email_service, require_role, tenant_db
from app.core.auth import CurrentUser
from app.core.errors import conflict
from app.models.base import utcnow
from app.modules.identity.models import ROLE_OWNER, ROLE_RECEPTION
from app.modules.payments.models import Plan, Shift
from app.modules.payments.schemas import PaymentIn, PaymentOut, PlanIn, PlanOut, ShiftIn, ShiftOut
from app.modules.payments.service import register_payment
from app.services.email import EmailService

router = APIRouter(tags=["payments"])
Db = Annotated[Session, Depends(tenant_db)]
Owner = Annotated[CurrentUser, Depends(require_role(ROLE_OWNER))]
Reception = Annotated[CurrentUser, Depends(require_role(ROLE_RECEPTION))]
Operator = Annotated[CurrentUser, Depends(require_role(ROLE_OWNER, ROLE_RECEPTION))]


@router.get("/plans", response_model=list[PlanOut])
def list_active_plans(actor: Operator, db: Db):
    return db.scalars(
        select(Plan)
        .where(Plan.gym_id == int(actor.gym_id), Plan.is_active.is_(True))
        .order_by(Plan.name, Plan.id)
    ).all()


@router.post("/plans", response_model=PlanOut, status_code=201)
def create_plan(data: PlanIn, actor: Owner, db: Db):
    name = " ".join(data.name.split())
    plan = Plan(gym_id=int(actor.gym_id), name=name, name_key=name.casefold(), price=data.price)
    db.add(plan)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(getattr(exc.orig, "diag", None), "constraint_name", None) != (
            "uq_plans_gym_id_name_key"
        ):
            raise
        raise conflict(
            "PLAN_EXISTS", "Ya existe un plan con ese nombre.", {"name": "Usa un nombre distinto."}
        ) from None
    return plan


@router.get("/shifts/current", response_model=ShiftOut | None)
def get_current_shift(actor: Reception, db: Db):
    return db.scalar(
        select(Shift).where(
            Shift.gym_id == int(actor.gym_id),
            Shift.user_id == int(actor.user_id),
            Shift.closed_at.is_(None),
        )
    )


@router.post("/shifts", response_model=ShiftOut, status_code=201)
def open_shift(data: ShiftIn, actor: Reception, db: Db):
    shift = Shift(
        gym_id=int(actor.gym_id),
        user_id=int(actor.user_id),
        opened_at=utcnow(),
        opening_cash=data.opening_cash,
    )
    db.add(shift)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if (
            getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            != "uq_shifts_open_user"
        ):
            raise
        raise conflict("SHIFT_ALREADY_OPEN", "Ya tienes un turno abierto.") from None
    return shift


@router.post("/payments", response_model=PaymentOut, status_code=201)
def post_payment(
    data: PaymentIn,
    response: Response,
    actor: Operator,
    db: Db,
    idempotency_key: Annotated[UUID, Header()],
    email: Annotated[EmailService, Depends(get_email_service)],
):
    payment, created = register_payment(db, actor, data, idempotency_key, email)
    if not created:
        response.status_code = 200
    return payment
