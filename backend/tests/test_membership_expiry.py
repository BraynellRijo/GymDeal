from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from app.core.config import get_settings
from app.modules.members.status import renewed_expiry

LOCAL = ZoneInfo("America/Santo_Domingo")


@pytest.fixture(autouse=True)
def business_settings(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/example")
    monkeypatch.setenv("SECRET_KEY", "test-only")
    monkeypatch.setenv("BUSINESS_TIMEZONE", LOCAL.key)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.parametrize(
    ("previous", "expected_day"),
    [(None, 17), (10, 17), (18, 17), (20, 19)],
)
def test_renewal_uses_payment_day_or_preserves_remaining_validity(previous, expected_day):
    # Jan 19 in UTC is still Jan 18 at the gym.
    paid_at = datetime(2026, 1, 19, 2, tzinfo=UTC)
    expires_at = datetime(2026, 1, previous, 23, 59, 59, tzinfo=LOCAL) if previous else None

    assert renewed_expiry(paid_at, expires_at, 30) == datetime(
        2026, 2, expected_day, 23, 59, 59, tzinfo=LOCAL
    )
