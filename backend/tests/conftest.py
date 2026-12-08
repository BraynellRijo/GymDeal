from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.config import get_settings
from app.core.db import create_database_engine

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture
def database(monkeypatch):
    import os

    engine = create_database_engine()
    url = engine.url
    engine.dispose()
    test_url = os.getenv("TEST_DATABASE_URL") or url.set(database="gymdeal_test").render_as_string(
        hide_password=False
    )
    monkeypatch.setenv("DATABASE_URL", test_url)
    get_settings.cache_clear()
    admin = create_database_engine()
    schema = f"test_{uuid4().hex}"
    try:
        with admin.begin() as connection:
            connection.execute(CreateSchema(schema))
        isolated = admin.url.update_query_dict({"options": f"-csearch_path={schema}"})
        monkeypatch.setenv("DATABASE_URL", isolated.render_as_string(hide_password=False))
        get_settings.cache_clear()
        config = Config(str(BACKEND / "alembic.ini"))
        command.upgrade(config, "head")
        yield config
    finally:
        with admin.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True, if_exists=True))
        admin.dispose()
        get_settings.cache_clear()
