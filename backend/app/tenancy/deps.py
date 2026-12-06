"""Dependencias de FastAPI: quién es el usuario y a qué gimnasio pertenece."""
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import forbidden, unauthorized
from app.core.security import decode_access_token
from app.db.session import get_db
from app.modules.identity.models import User
from app.tenancy.filter import bind_tenant

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class TenantContext:
    user_id: int
    gym_id: int
    role: str


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)
) -> User:
    """Valida el token Y revalida al usuario contra la BD en cada petición.

    Así, desactivar una cuenta corta sus sesiones abiertas de inmediato (HU-02).
    """
    claims = decode_access_token(creds.credentials) if creds else None
    if not claims:
        raise unauthorized()
    user = db.scalar(select(User).where(User.id == int(claims["sub"])))
    if user is None or not user.is_active or user.gym_id != claims.get("gym_id"):
        raise unauthorized("Tu sesión ya no es válida. Inicia sesión de nuevo.")
    return user


def tenant_context(user: User = Depends(current_user)) -> TenantContext:
    return TenantContext(user_id=user.id, gym_id=user.gym_id, role=user.role)


def tenant_db(ctx: TenantContext = Depends(tenant_context), db: Session = Depends(get_db)) -> Iterator[Session]:
    """Sesión atada al gimnasio del usuario. Usa ESTA en todos los endpoints de negocio."""
    bind_tenant(db, ctx.gym_id)
    yield db


def require_role(*roles: str) -> Callable[..., TenantContext]:
    """Restringe un endpoint por rol (403 si no coincide). Ej.: `Depends(require_role("DUENO"))`."""

    def dep(ctx: TenantContext = Depends(tenant_context)) -> TenantContext:
        if ctx.role not in roles:
            raise forbidden()
        return ctx

    return dep