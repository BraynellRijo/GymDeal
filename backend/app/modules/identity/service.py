"""Registro self-service, verificación de correo y reenvío."""

import hashlib
import secrets
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, conflict
from app.core.security import hash_password
from app.models.base import utcnow
from app.modules.identity.models import ROLE_OWNER, EmailVerification, Gym, User
from app.modules.identity.schemas import RegisterIn
from app.services.email import EmailService

EMAIL_IN_USE = "Este correo ya está en uso."


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _issue_token(db: Session, user: User) -> str:
    """Crea un enlace nuevo (válido 24 h) e invalida los anteriores del usuario."""
    db.scalar(select(User).where(User.id == user.id).with_for_update())
    now = utcnow()
    db.execute(
        update(EmailVerification)
        .where(
            EmailVerification.user_id == user.id,
            EmailVerification.used_at.is_(None),
            EmailVerification.invalidated_at.is_(None),
        )
        .values(invalidated_at=now)
    )
    token = secrets.token_urlsafe(32)
    s = get_settings()
    db.add(
        EmailVerification(
            user_id=user.id,
            token_hash=_hash(token),
            expires_at=now + timedelta(hours=s.verification_hours),
        )
    )
    return token


def _send_verification(emails: EmailService, user: User, token: str) -> None:
    emails.send_verification(
        user.email,
        gym_name=user.gym.name,
        owner_name=user.name,
        token=token,
        expires_hours=get_settings().verification_hours,
    )


def register(db: Session, data: RegisterIn, emails: EmailService) -> User:
    """Crea el gimnasio (tenant) y su usuario Dueño en una sola transacción."""
    gym = Gym(name=data.gym_name, phone=data.phone)
    user = User(
        gym=gym,
        name=data.full_name,
        email=data.email,
        role=ROLE_OWNER,
        password_hash=hash_password(data.password),
    )
    db.add_all([gym, user])
    try:
        db.flush()  # el índice único del correo es la defensa final contra registros simultáneos
    except IntegrityError:
        db.rollback()
        raise conflict("EMAIL_IN_USE", EMAIL_IN_USE, {"email": EMAIL_IN_USE}) from None
    token = _issue_token(db, user)
    db.commit()
    _send_verification(
        emails, user, token
    )  # si el correo falla, la cuenta existe y se puede reenviar
    return user


def verify_email(db: Session, token: str) -> None:
    row = db.scalar(select(EmailVerification).where(EmailVerification.token_hash == _hash(token)))
    if row is None:
        raise AppError(400, "VERIFICATION_INVALID", "El enlace no es válido.")
    user = db.scalar(select(User).where(User.id == row.user_id).with_for_update())
    db.refresh(row)
    if row.used_at is not None:
        raise AppError(400, "VERIFICATION_USED", "Este enlace ya fue utilizado.")
    if row.invalidated_at is not None:
        raise AppError(
            400,
            "VERIFICATION_REPLACED",
            "Este enlace ya no sirve porque pediste uno nuevo. Usa el más reciente.",
        )
    if row.expires_at <= utcnow():
        raise AppError(400, "VERIFICATION_EXPIRED", "El enlace venció. Pide uno nuevo.")
    row.used_at = utcnow()
    user.email_confirmed = True
    db.commit()


def resend_verification(
    db: Session, emails: EmailService, *, email: str | None, token: str | None
) -> None:
    """Silencioso a propósito: no revela si el correo existe. Solo actúa sobre cuentas sin
    confirmar.
    """
    user = None
    if email:
        user = db.scalar(select(User).where(User.email == email))
    elif token:
        row = db.scalar(
            select(EmailVerification).where(EmailVerification.token_hash == _hash(token))
        )
        user = db.get(User, row.user_id) if row else None
    if user is None or user.email_confirmed or not user.is_active:
        return
    new_token = _issue_token(db, user)
    db.commit()
    _send_verification(emails, user, new_token)
