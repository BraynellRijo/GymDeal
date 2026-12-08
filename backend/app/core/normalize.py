"""Normalización y validación de datos de entrada (se reutiliza en todos los módulos)."""

import re
import unicodedata
from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, EmailStr

from app.core.errors import UserMessage


def normalize_email(value: str) -> str:
    return value.strip().lower()


def _norm(v):
    return normalize_email(v) if isinstance(v, str) else v


def _strip(v):
    return v.strip() if isinstance(v, str) else v


def _required(v: str) -> str:
    if not v:
        raise UserMessage("Este campo es obligatorio.")
    return v


# " Juan@Gym.com " -> "juan@gym.com" (antes de validar el formato).
NormalizedEmail = Annotated[EmailStr, BeforeValidator(_norm)]

# Texto obligatorio: se recorta y no puede quedar vacío ("   " cuenta como vacío).
RequiredText = Annotated[str, BeforeValidator(_strip), AfterValidator(_required)]

_PHONE = re.compile(r"^\+?[0-9][0-9 ()\-]{5,18}[0-9]$")


def _phone(v: str) -> str:
    digits = re.sub(r"\D", "", v)
    if not _PHONE.match(v) or not 7 <= len(digits) <= 15:
        raise UserMessage(
            "Teléfono inválido. Usa solo números, espacios o guiones. Ej.: 809-555-1234."
        )
    return v


# Teléfono: solo dígitos, espacios, guiones, paréntesis y un + inicial; entre 7 y 15 dígitos.
Phone = Annotated[str, BeforeValidator(_strip), AfterValidator(_required), AfterValidator(_phone)]

PASSWORD_RULE = "La contraseña debe tener mínimo 8 caracteres, una letra mayúscula y un número."


def _password(v: str) -> str:
    if not v:
        raise UserMessage("Este campo es obligatorio.")
    if len(v) < 8 or not re.search(r"[A-Z]", v) or not re.search(r"\d", v):
        raise UserMessage(PASSWORD_RULE)
    return v


# Política de contraseña: mínimo 8 caracteres, una mayúscula y un número.
Password = Annotated[str, AfterValidator(_password)]


def document_key(value: str) -> str:
    """Documento comparable: sin espacios, guiones ni puntos, en mayúsculas
    ('001-0000000-0' == '00100000000').
    """
    return re.sub(r"[^0-9A-Za-z]", "", value).upper()


def search_key(value: str) -> str:
    """Texto para buscar sin distinguir mayúsculas, acentos ni espacios extra ('José
    Pérez' -> 'jose perez').
    """
    base = unicodedata.normalize("NFKD", value)
    base = "".join(c for c in base if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", base).strip().lower()
