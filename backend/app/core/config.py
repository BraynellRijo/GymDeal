from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    frontend_url: str = "http://localhost:5173"
    cors_origins: str | None = None
    business_timezone: str = "America/Santo_Domingo"
    verification_hours: int = Field(default=24, gt=0)
    database_url: str = Field(min_length=1)
    secret_key: SecretStr = Field(min_length=1)
    token_expire_minutes: int = Field(default=60, gt=0)


@lru_cache
def get_settings() -> Settings:
    load_dotenv(ENV_FILE, override=False)
    return Settings()
