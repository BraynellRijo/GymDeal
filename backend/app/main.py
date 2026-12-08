from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker

from app.api.router import api_router, health
from app.core.config import get_settings
from app.core.db import create_database_engine
from app.core.errors import register_error_handlers
from app.services.email import EmailConfig, EmailService


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = create_database_engine()
    try:
        app.state.sessions = sessionmaker(engine, expire_on_commit=False)
        app.state.email_service = EmailService(EmailConfig.from_env())
        yield
    finally:
        engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="GymDeal", lifespan=lifespan, docs_url="/api/docs", openapi_url="/api/openapi.json"
    )
    origins = settings.cors_origins or settings.frontend_url
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in origins.split(",")],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    app.include_router(api_router)
    app.add_api_route("/health", health, methods=["GET"])
    return app


app = create_app()
