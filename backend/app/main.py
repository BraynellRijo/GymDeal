from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from app.core.db import create_database_engine
from app.services.email import EmailConfig, EmailService


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = create_database_engine()
    try:
        app.state.sessions = sessionmaker(engine)
        app.state.email_service = EmailService(EmailConfig.from_env())
        yield
    finally:
        engine.dispose()


app = FastAPI(title="GymDeal", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}
