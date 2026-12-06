from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

engine = create_engine(get_settings().database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Sesión SIN filtro de gimnasio. Solo para lo que ocurre antes de saber quién es el usuario (login)."""
    with SessionLocal() as db:
        yield db