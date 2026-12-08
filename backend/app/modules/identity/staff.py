"""Operaciones de personal dentro del gimnasio autenticado."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import conflict, forbidden, not_found, unauthorized
from app.core.security import hash_password, verify_password
from app.modules.identity.models import ROLE_OWNER, ROLE_RECEPTION, Gym, User
from app.modules.identity.schemas import ReceptionistIn

LIMIT_MESSAGE = "El límite es de 2 recepcionistas activos."


def lock_gym(db: Session, gym_id: int) -> None:
    db.execute(select(Gym).where(Gym.id == gym_id).with_for_update()).scalar_one()


def check_capacity(db: Session, gym_id: int) -> None:
    count = db.scalar(
        select(func.count())
        .select_from(User)
        .where(
            User.gym_id == gym_id,
            User.role == ROLE_RECEPTION,
            User.is_active.is_(True),
        )
    )
    if count >= 2:
        raise conflict("RECEPTION_LIMIT", LIMIT_MESSAGE)


def list_staff(db: Session, gym_id: int):
    return db.scalars(
        select(User)
        .where(
            User.gym_id == gym_id,
            User.role == ROLE_RECEPTION,
        )
        .order_by(User.id)
    ).all()


def create_staff(db: Session, gym_id: int, data: ReceptionistIn) -> User:
    lock_gym(db, gym_id)
    check_capacity(db, gym_id)
    user = User(
        gym_id=gym_id,
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.temp_password),
        role=ROLE_RECEPTION,
        email_confirmed=True,
        must_change_password=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise conflict(
            "EMAIL_IN_USE", "Este correo ya está en uso.", {"email": "Este correo ya está en uso."}
        ) from None
    return user


def set_active(db: Session, gym_id: int, user_id: int, active: bool) -> User:
    lock_gym(db, gym_id)
    user = db.scalar(select(User).where(User.gym_id == gym_id, User.id == user_id))
    if user is None:
        raise not_found()
    if user.role == ROLE_OWNER:
        raise forbidden("El dueño no puede desactivarse.")
    if active and not user.is_active:
        check_capacity(db, gym_id)
    if user.is_active != active:
        user.session_version += 1
    user.is_active = active
    db.commit()
    return user


def change_password(db: Session, user: User, current_password: str, password: str) -> None:
    expected_version = user.session_version
    user = db.scalar(
        select(User)
        .where(User.id == user.id, User.gym_id == user.gym_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not user.is_active or user.session_version != expected_version:
        raise unauthorized("Tu sesión ya no es válida. Inicia sesión de nuevo.")
    if not verify_password(current_password, user.password_hash):
        raise forbidden("La contraseña actual no es correcta.")
    if verify_password(password, user.password_hash):
        raise conflict("PASSWORD_REUSED", "La contraseña nueva debe ser diferente.")
    user.password_hash = hash_password(password)
    user.must_change_password = False
    user.session_version += 1
    db.commit()
