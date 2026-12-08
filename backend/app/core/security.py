"""Contraseñas (bcrypt)."""

import base64
import hashlib

import bcrypt


def _prehash(password: str) -> bytes:
    # bcrypt solo lee 72 bytes: se pre-hashea para aceptar contraseñas largas sin truncarlas en
    # silencio.
    return base64.b64encode(hashlib.sha256(password.encode()).digest())


def hash_password(password: str) -> str:
    return bcrypt.hashpw(_prehash(password), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(_prehash(password), password_hash.encode())
    except ValueError:
        return False
