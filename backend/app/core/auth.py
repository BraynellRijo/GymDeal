from datetime import UTC, datetime, timedelta

import jwt
from pydantic import BaseModel, ConfigDict, Field

from .config import get_settings


class CurrentUser(BaseModel):
    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)
    user_id: str = Field(min_length=1)
    gym_id: str = Field(min_length=1)
    session_version: int = 0
    rol: str = Field(min_length=1)


def issue_token(user: CurrentUser) -> str:
    settings = get_settings()
    expiry = datetime.now(UTC) + timedelta(minutes=settings.token_expire_minutes)
    return jwt.encode(
        {**user.model_dump(), "exp": expiry},
        settings.secret_key.get_secret_value(),
        algorithm="HS256",
    )


def validate_token(token: str) -> CurrentUser:
    payload = jwt.decode(
        token,
        get_settings().secret_key.get_secret_value(),
        algorithms=["HS256"],
        options={"require": ["gym_id", "exp"]},
    )
    # Las sesiones emitidas antes de la integración usaban sub y role.
    if "sub" in payload and "user_id" not in payload and "role" in payload:
        payload.update(user_id=payload["sub"], rol=payload["role"])
        if type(payload["gym_id"]) is int:
            payload["gym_id"] = str(payload["gym_id"])
    return CurrentUser.model_validate(payload)
