from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url

from .config import get_settings


def create_database_engine() -> Engine:
    url = make_url(get_settings().database_url)
    if url.drivername not in {"postgresql", "postgresql+psycopg"}:
        raise ValueError("DATABASE_URL debe apuntar a PostgreSQL.")
    return create_engine(url.set(drivername="postgresql+psycopg"), pool_pre_ping=True)
