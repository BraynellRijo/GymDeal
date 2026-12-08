"""Registro de módulos. Cada módulo agrega su router aquí (una línea) y no toca nada más."""

from fastapi import APIRouter

from app.modules.identity.routes import router as identity_router
from app.modules.identity.staff_routes import router as staff_router
from app.modules.members.routes import router as members_router
from app.modules.payments.routes import router as payments_router

api_router = APIRouter(prefix="/api")


@api_router.get("/health", tags=["system"])
def health():
    return {"status": "ok"}


api_router.include_router(staff_router)
api_router.include_router(identity_router)
api_router.include_router(members_router)
api_router.include_router(payments_router)
