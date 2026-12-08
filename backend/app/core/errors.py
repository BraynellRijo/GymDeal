"""Errores de la API con un formato único, que el frontend entiende (code, message, fields).

{"error": {"code": "VALIDATION", "message": "...", "fields": {"email": "..."}}}
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class UserMessage(ValueError):
    """Lánzala desde un validador de Pydantic: su texto (ya en español) se muestra tal cual
    en el campo.
    """


class AppError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        fields: dict[str, str] | None = None,
        extra: dict | None = None,
    ):
        super().__init__(message)
        self.status, self.code, self.message, self.fields, self.extra = (
            status,
            code,
            message,
            fields or {},
            extra or {},
        )


def unauthorized(message: str = "Debes iniciar sesión.") -> AppError:
    return AppError(401, "UNAUTHORIZED", message)


def forbidden(message: str = "No tienes permiso para esta acción.") -> AppError:
    return AppError(403, "FORBIDDEN", message)


def not_found(message: str = "No se encontró el recurso.") -> AppError:
    # Un recurso de otro gimnasio responde igual que uno inexistente: no se revela que existe.
    return AppError(404, "NOT_FOUND", message)


def conflict(
    code: str, message: str, fields: dict[str, str] | None = None, extra: dict | None = None
) -> AppError:
    return AppError(409, code, message, fields, extra)


def _body(
    code: str, message: str, fields: dict[str, str] | None = None, extra: dict | None = None
) -> dict:
    return {"error": {"code": code, "message": message, "fields": fields or {}, **(extra or {})}}


_FIELD_MESSAGES = {
    "missing": "Este campo es obligatorio.",
    "string_too_short": "Este campo es obligatorio.",
    "value_error": "El formato no es válido.",
    "string_pattern_mismatch": "El formato no es válido.",
}


def _field_name(loc: tuple) -> str:
    parts = [str(p) for p in loc if p not in ("body", "query", "path")]
    return ".".join(parts) or "_"


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, e: AppError):
        return JSONResponse(_body(e.code, e.message, e.fields, e.extra), status_code=e.status)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, e: RequestValidationError):
        fields: dict[str, str] = {}
        for err in e.errors():
            name = _field_name(err["loc"])
            if name in fields:
                continue
            cause = err.get("ctx", {}).get("error")
            if isinstance(cause, UserMessage):
                fields[name] = str(cause)
            else:
                fields[name] = _FIELD_MESSAGES.get(err["type"], "El valor no es válido.")
        return JSONResponse(
            _body("VALIDATION", "Revisa los campos marcados.", fields), status_code=422
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, e: StarletteHTTPException):
        code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}.get(e.status_code, "ERROR")
        return JSONResponse(_body(code, str(e.detail)), status_code=e.status_code)
