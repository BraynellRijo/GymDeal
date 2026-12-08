from datetime import UTC
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.errors import AppError, conflict
from app.models.base import utcnow
from app.modules.identity.models import ROLE_RECEPTION, Gym
from app.modules.members.models import Member
from app.modules.members.status import renewed_expiry
from app.modules.payments.models import PLAN_DURATION_DAYS, Payment, Plan, Shift
from app.modules.payments.schemas import PaymentIn
from app.services.email import EmailService


def register_payment(
    db: Session, actor: CurrentUser, data: PaymentIn, key: UUID, email: EmailService
) -> tuple[Payment, bool]:
    gym_id, user_id = int(actor.gym_id), int(actor.user_id)
    # Serializa la comprobación de la clave y la extensión de vigencia dentro del gimnasio.
    gym = db.scalars(select(Gym).where(Gym.id == gym_id).with_for_update()).one()
    existing = db.scalar(
        select(Payment).where(Payment.gym_id == gym_id, Payment.idempotency_key == key)
    )
    if existing is not None:
        if (
            existing.user_id,
            existing.member_id,
            existing.plan_id,
            existing.method,
            existing.reference,
        ) != (user_id, data.member_id, data.plan_id, data.method, data.reference):
            raise conflict("PAYMENT_KEY_REUSED", "Esta clave ya corresponde a otro cobro.")
        return existing, False

    shift = None
    if actor.rol == ROLE_RECEPTION:
        shift = db.scalar(
            select(Shift)
            .where(Shift.gym_id == gym_id, Shift.user_id == user_id, Shift.closed_at.is_(None))
            .with_for_update()
        )
        if shift is None:
            raise conflict("SHIFT_REQUIRED", "Abre tu turno con el fondo inicial antes de cobrar.")

    member = db.scalar(
        select(Member).where(Member.gym_id == gym_id, Member.id == data.member_id).with_for_update()
    )
    plan = db.scalar(
        select(Plan)
        .where(Plan.gym_id == gym_id, Plan.id == data.plan_id, Plan.is_active.is_(True))
        .with_for_update()
    )
    fields = {}
    if member is None:
        fields["member_id"] = "Selecciona un socio válido."
    if plan is None:
        fields["plan_id"] = "Selecciona un plan activo."
    if data.reference is not None and data.method != "TRANSFERENCIA":
        fields["reference"] = "La referencia solo aplica a transferencias."
    if fields:
        raise AppError(422, "VALIDATION", "Revisa los campos marcados.", fields)

    paid_at = utcnow()
    expiry = renewed_expiry(paid_at, member.membership_expires_at, PLAN_DURATION_DAYS)
    payment = Payment(
        gym_id=gym_id,
        member_id=member.id,
        user_id=user_id,
        plan_id=plan.id,
        shift_id=shift.id if shift else None,
        idempotency_key=key,
        plan_name=plan.name,
        amount=plan.price,
        method=data.method,
        reference=data.reference,
        paid_at=paid_at,
        valid_until=expiry.astimezone(UTC),
    )
    member.membership_expires_at = payment.valid_until
    db.add(payment)
    db.commit()

    result = email.send_payment_receipt(
        member.email,
        gym_name=gym.name,
        member_name=member.full_name,
        receipt_number=str(payment.id),
        paid_at=paid_at.astimezone(expiry.tzinfo),
        plan_name=payment.plan_name,
        amount=payment.amount,
        method=data.method.title(),
        valid_until=expiry,
        reference=data.reference,
    )
    if result.ok:
        payment.receipt_status = "ENVIADO"
        db.commit()
    return payment, True
