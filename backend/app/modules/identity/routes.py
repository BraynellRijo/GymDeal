from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import current_user, get_email_service
from app.core.auth import CurrentUser, issue_token
from app.core.db import get_db
from app.core.errors import AppError, unauthorized
from app.core.security import verify_password
from app.models.base import utcnow
from app.modules.identity import service
from app.modules.identity.models import User
from app.modules.identity.schemas import (
    LoginIn,
    MeOut,
    MessageOut,
    RegisterIn,
    RegisterOut,
    ResendIn,
    TokenOut,
    VerifyIn,
)
from app.services.email import EmailService

router = APIRouter(prefix="/auth", tags=["auth"])

# Mensaje genérico: no revela si el correo existe.
_BAD_CREDENTIALS = "Correo o contraseña incorrectos."


@router.post("/register", response_model=RegisterOut, status_code=201)
def register(
    data: RegisterIn,
    emails: Annotated[EmailService, Depends(get_email_service)],
    db: Annotated[Session, Depends(get_db)],
):
    user = service.register(db, data, emails)
    return RegisterOut(
        email=user.email, message="Cuenta creada. Revisa tu correo para confirmarla."
    )


@router.post("/verify-email", response_model=MessageOut)
def verify_email(data: VerifyIn, db: Annotated[Session, Depends(get_db)]):
    service.verify_email(db, data.token)
    return MessageOut(message="Correo confirmado. Ya puedes iniciar sesión.")


@router.post("/resend-verification", response_model=MessageOut)
def resend_verification(
    data: ResendIn,
    emails: Annotated[EmailService, Depends(get_email_service)],
    db: Annotated[Session, Depends(get_db)],
):
    service.resend_verification(db, emails, email=data.email, token=data.token)
    return MessageOut(message="Si la cuenta está pendiente de confirmar, enviamos un nuevo enlace.")


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Annotated[Session, Depends(get_db)]):
    user = db.scalar(select(User).where(User.email == data.email))
    if user is None or not user.is_active or not verify_password(data.password, user.password_hash):
        raise unauthorized(_BAD_CREDENTIALS)
    if (
        not user.email_confirmed
    ):  # solo se dice DESPUÉS de validar la contraseña, para no revelar cuentas
        raise AppError(
            403,
            "EMAIL_NOT_CONFIRMED",
            "Debes confirmar tu correo antes de iniciar sesión.",
            extra={"email": user.email},
        )
    user.last_login_at = utcnow()
    db.commit()
    return TokenOut(
        access_token=issue_token(
            CurrentUser(user_id=str(user.id), gym_id=str(user.gym_id), rol=user.role,
                        session_version=user.session_version)
        )
    )


@router.get("/me", response_model=MeOut)
def me(user: Annotated[User, Depends(current_user)]):
    return MeOut(
        must_change_password=user.must_change_password,
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        gym_id=user.gym_id,
        gym_name=user.gym.name,
    )
