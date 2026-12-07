from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from pydantic import ValidationError

from app.core.auth import CurrentUser, validate_token
from app.services.email import EmailService

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> CurrentUser:
    if credentials:
        try:
            return validate_token(credentials.credentials)
        except (InvalidTokenError, ValidationError, TypeError, OverflowError):
            pass
    raise HTTPException(401, "Token inválido o ausente", headers={"WWW-Authenticate": "Bearer"})


def get_email_service(request: Request) -> EmailService:
    return request.app.state.email_service
