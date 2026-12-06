"""Configuración leída de variables de entorno (o del archivo .env en la raíz del repo)."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    env: str = "dev"
    database_url: str = "postgresql+psycopg://gymdeal:gymdeal@localhost:5432/gymdeal"
    # Cambiar en cualquier entorno que no sea tu máquina. Nunca se sube al repositorio.
    secret_key: str = "dev-only-change-me-dev-only-change-me"
    access_token_minutes: int = 480
    cors_origins: str = "http://localhost:5173"
    frontend_url: str = "http://localhost:5173"
    verification_hours: int = 24
    # Correo de pruebas local (Mailpit del docker compose): captura los correos sin enviarlos a nadie.
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    mail_from: str = "GymDeal <no-reply@gymdeal.local>"
    # Zona horaria del negocio: la vigencia de una membresía termina a las 23:59:59 de esta hora local.
    business_timezone: str = "America/Santo_Domingo"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()