from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.tenancy import filter as _tenant_filter  # noqa: F401


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="GymDeal API",
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json"
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_error_handlers(app)
    app.include_router(api_router)

    return app


app = create_app()