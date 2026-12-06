import re
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app.core.errors import UserMessage
from app.core.normalize import NormalizedEmail, Phone, RequiredText


def _doc(v: str) -> str:
    if not re.search(r"[0-9A-Za-z]", v):
        raise UserMessage("Documento inválido. Ingresa una cédula o un pasaporte.")
    return v


Document = Annotated[RequiredText, AfterValidator(_doc)]


class MemberIn(BaseModel):
    full_name: RequiredText = Field(max_length=120)
    document: Document = Field(max_length=30)
    email: NormalizedEmail
    phone: Phone


class MemberOut(BaseModel):
    id: int
    full_name: str
    document: str
    email: str
    phone: str
    checkin_code: str
    membership_expires_at: datetime | None
    status: str  # VERDE | AMARILLO | ROJO
    days_remaining: int | None  # >= 0 restantes; < 0 días de atraso; null = sin membresía
    plan_name: str | None = None  # lo llena HU-05 cuando existan pagos con plan
    created_at: datetime


class MemberList(BaseModel):
    items: list[MemberOut]
    total: int