from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session

from .config import get_settings


def create_database_engine() -> Engine:
    url = make_url(get_settings().database_url)
    if url.drivername not in {"postgresql", "postgresql+psycopg"}:
        raise ValueError("DATABASE_URL debe apuntar a PostgreSQL.")
    return create_engine(url.set(drivername="postgresql+psycopg"), pool_pre_ping=True)


def get_db(request: Request) -> Iterator[Session]:
    """Abre una sesión por petición. Las rutas de socios la vinculan al gimnasio."""
    with request.app.state.sessions() as session:
        yield session
