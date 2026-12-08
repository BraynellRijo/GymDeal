from alembic import context

from app.core.db import create_database_engine
from app.models import metadata
from app.modules.identity import models as identity_models  # noqa: F401
from app.modules.members import models as member_models  # noqa: F401
from app.modules.payments import models as payment_models  # noqa: F401

engine = create_database_engine()
try:
    if context.is_offline_mode():
        context.configure(url=engine.url, target_metadata=metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
    else:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=metadata)
            with context.begin_transaction():
                context.run_migrations()
finally:
    engine.dispose()
