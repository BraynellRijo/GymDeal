"""Dependencias de FastAPI: quién es el usuario y a qué gimnasio pertenece."""

from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, validate_token
from app.core.db import get_db
from app.core.errors import forbidden, unauthorized
from app.modules.identity.models import User
from app.services.email import EmailService
from app.tenancy.filter import bind_tenant

_bearer = HTTPBearer(auto_error=False)


def current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Valida el token Y revalida al usuario contra la BD en cada petición.

    Así, desactivar una cuenta corta sus sesiones abiertas de inmediato.
    """
    if not creds:
        raise unauthorized()
    try:
        identity = validate_token(creds.credentials)
        user_id, gym_id = int(identity.user_id), int(identity.gym_id)
    except (InvalidTokenError, ValidationError, ValueError, TypeError, OverflowError):
        raise unauthorized() from None
    user = db.scalar(select(User).where(User.id == user_id, User.gym_id == gym_id))
    if user is None or not user.is_active or user.session_version != identity.session_version:
        raise unauthorized("Tu sesión ya no es válida. Inicia sesión de nuevo.")
    return user


def get_current_user(user: Annotated[User, Depends(current_user)]) -> CurrentUser:
    if user.must_change_password:
        raise forbidden("Debes cambiar tu contraseña temporal antes de continuar.")
    return CurrentUser(
        user_id=str(user.id),
        gym_id=str(user.gym_id),
        rol=user.role,
        session_version=user.session_version,
    )


def tenant_db(
    ctx: Annotated[CurrentUser, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]
) -> Iterator[Session]:
    """Sesión atada al gimnasio del usuario. Usa ESTA en todos los endpoints de negocio."""
    bind_tenant(db, int(ctx.gym_id))
    yield db


def require_role(*roles: str) -> Callable[..., CurrentUser]:
    """Restringe un endpoint por rol (403 si no coincide). Ej.: `Depends(require_role("DUENO"))`."""

    def dep(ctx: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if ctx.rol not in roles:
            raise forbidden()
        return ctx

    return dep


def get_email_service(request: Request) -> EmailService:
    return request.app.state.email_service
