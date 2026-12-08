"""Semáforo de la membresía. Calcula la vigencia en la zona horaria del gimnasio.

VERDE     más de 3 días de vigencia
AMARILLO  de 0 a 3 días (0 = vence hoy; sigue pudiendo entrar)
ROJO      vencida o sin pagos
"""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.core.config import get_settings

VERDE, AMARILLO, ROJO = "VERDE", "AMARILLO", "ROJO"
STATUSES = (VERDE, AMARILLO, ROJO)
YELLOW_DAYS = 3


def _tz() -> ZoneInfo:
    return ZoneInfo(get_settings().business_timezone)


def local_today(now: datetime | None = None) -> date:
    return (now or datetime.now(_tz())).astimezone(_tz()).date()


def renewed_expiry(
    paid_at: datetime, current_expiry: datetime | None, duration_days: int
) -> datetime:
    """Extend the remaining validity or start from the local payment day."""
    zone = _tz()
    start = max(paid_at, current_expiry) if current_expiry is not None else paid_at
    last_day = start.astimezone(zone).date() + timedelta(days=duration_days)
    return datetime.combine(last_day, time(23, 59, 59), tzinfo=zone)


def days_remaining(expires_at: datetime | None, now: datetime | None = None) -> int | None:
    """Días hasta el vencimiento (0 = hoy, negativo = días de atraso). None si nunca ha pagado."""
    if expires_at is None:
        return None
    return (expires_at.astimezone(_tz()).date() - local_today(now)).days


def membership_status(expires_at: datetime | None, now: datetime | None = None) -> str:
    d = days_remaining(expires_at, now)
    if d is None or d < 0:
        return ROJO
    return AMARILLO if d <= YELLOW_DAYS else VERDE


def status_bounds(now: datetime | None = None) -> tuple[datetime, datetime]:
    """(medianoche de hoy, medianoche de hoy+4 días) en hora local: los cortes para filtrar
    por estado en SQL.
    """
    today = local_today(now)
    start = datetime.combine(today, time.min, tzinfo=_tz())
    return start, start + timedelta(days=YELLOW_DAYS + 1)
