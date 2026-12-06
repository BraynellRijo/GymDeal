"""Configuración del servicio de correo, leída de variables de entorno."""

import os
from collections.abc import Mapping
from dataclasses import dataclass

SECURITY_MODES = ("none", "starttls", "ssl")


@dataclass(frozen=True)
class EmailConfig:
    host: str = "localhost"
    port: int = 1025
    user: str = ""
    password: str = ""
    # "none" para MailHog local, "starttls" (puerto 587/2525) o "ssl" (puerto 465).
    security: str = "none"
    mail_from: str = "no-reply@gymdeal.local"
    from_name: str = "GymDeal"
    # Base de los enlaces que llevan los correos (verificación, inicio de sesión).
    frontend_url: str = "http://localhost:5173"
    timeout: float = 10.0

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "EmailConfig":
        env = os.environ if env is None else env

        security = env.get("SMTP_SECURITY", "none").strip().lower()
        if security not in SECURITY_MODES:
            raise ValueError(
                f"SMTP_SECURITY debe ser uno de {SECURITY_MODES}, no '{security}'"
            )

        return cls(
            host=env.get("SMTP_HOST", cls.host),
            port=int(env.get("SMTP_PORT", cls.port)),
            user=env.get("SMTP_USER", ""),
            password=env.get("SMTP_PASSWORD", ""),
            security=security,
            mail_from=env.get("MAIL_FROM", cls.mail_from),
            from_name=env.get("MAIL_FROM_NAME", cls.from_name),
            frontend_url=env.get("FRONTEND_URL", cls.frontend_url).rstrip("/"),
            timeout=float(env.get("SMTP_TIMEOUT", cls.timeout)),
        )
