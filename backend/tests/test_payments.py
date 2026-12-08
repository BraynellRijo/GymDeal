from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_email_service
from app.core.db import create_database_engine
from app.main import create_app
from app.modules.payments.models import Payment, Plan
from app.services.email import EmailConfig, EmailService
from tests.test_integration import RecordingSender, register_and_log_in


@pytest.fixture
def checkout(database):
    app = create_app()
    sender = RecordingSender()
    app.dependency_overrides[get_email_service] = lambda: EmailService(EmailConfig(), sender=sender)
    with TestClient(app) as client:
        owner = register_and_log_in(client, sender, "pagos")
        member = client.post(
            "/api/members",
            headers=owner,
            json={
                "full_name": "Rosa Pérez",
                "document": "001-01",
                "phone": "8095550199",
                "email": "rosa@example.com",
            },
        )
        assert member.status_code == 201, member.text
        plan = client.post("/api/plans", headers=owner, json={"name": "Mensual", "price": "900.50"})
        assert plan.status_code == 201, plan.text
        yield client, owner, sender, member.json(), plan.json()


def test_concurrent_retries_charge_once_at_the_plan_price(checkout):
    client, owner, sender, member, plan = checkout
    headers = {**owner, "Idempotency-Key": str(uuid4())}
    body = {
        "member_id": member["id"],
        "plan_id": plan["id"],
        "method": "TRANSFERENCIA",
        "reference": "Banco 123",
    }
    with ThreadPoolExecutor(2) as pool:
        responses = list(
            pool.map(lambda _: client.post("/api/payments", headers=headers, json=body), range(2))
        )
    assert all(r.status_code in (200, 201) for r in responses), [r.text for r in responses]
    first, second = (r.json() for r in responses)
    assert first["id"] == second["id"]
    assert first["amount"] == "900.50"
    assert len(sender.messages) == 2  # Activación y exactamente un comprobante.
    assert "Banco 123" in sender.messages[-1].get_body(preferencelist=("plain",)).get_content()
    profile = client.get(f"/api/members/{member['id']}", headers=owner).json()
    assert profile["status"] == "VERDE"
    assert profile["plan_name"] == "Mensual"
    assert profile["membership_expires_at"] == first["valid_until"]
    different = client.post("/api/payments", headers=headers, json={**body, "reference": "otro"})
    assert different.status_code == 409


def test_email_failure_does_not_undo_payment_or_membership(checkout, monkeypatch):
    client, owner, sender, member, plan = checkout

    def unavailable(_message):
        raise OSError("SMTP offline")

    monkeypatch.setattr(sender, "send", unavailable)
    body = {"member_id": member["id"], "plan_id": plan["id"], "method": "EFECTIVO"}
    headers = {**owner, "Idempotency-Key": str(uuid4())}
    result = client.post("/api/payments", headers=headers, json=body)
    assert result.status_code == 201, result.text
    assert result.json()["receipt_status"] == "NO_ENVIADO"
    access = client.get(
        "/api/members/access", params={"code": member["checkin_code"]}, headers=owner
    )
    assert access.json()["status"] == "VERDE"
    retry = client.post("/api/payments", headers=headers, json=body)
    assert retry.status_code == 200
    assert retry.json() == result.json()


def test_invalid_payments_leave_member_unchanged(checkout):
    client, owner, sender, member, plan = checkout
    other = register_and_log_in(client, sender, "otro")
    body = {"member_id": member["id"], "plan_id": plan["id"], "method": "EFECTIVO"}
    for fields, changes, auth in [
        ({"amount"}, {"amount": "1"}, owner),
        ({"reference"}, {"reference": "referencia en efectivo"}, owner),
        ({"reference"}, {"method": "TRANSFERENCIA", "reference": "A" * 51}, owner),
        ({"member_id", "plan_id"}, {}, other),
    ]:
        headers = {**auth, "Idempotency-Key": str(uuid4())}
        result = client.post("/api/payments", headers=headers, json={**body, **changes})
        assert result.status_code == 422
        assert set(result.json()["error"]["fields"]) == fields

    engine = create_database_engine()
    try:
        with Session(engine) as db:
            db.get(Plan, plan["id"]).is_active = False
            db.commit()
        result = client.post(
            "/api/payments", headers={**owner, "Idempotency-Key": str(uuid4())}, json=body
        )
        assert result.status_code == 422
        assert "plan_id" in result.json()["error"]["fields"]
        with Session(engine) as db:
            assert db.scalars(select(Payment)).all() == []
    finally:
        engine.dispose()
    current = client.get(f"/api/members/{member['id']}", headers=owner)
    assert current.json()["membership_expires_at"] is None


def test_reception_must_open_own_shift_to_charge(checkout):
    client, owner, _, member, plan = checkout
    email = "turno@example.com"
    result = client.post(
        "/api/staff",
        headers=owner,
        json={
            "name": "Recepción",
            "email": email,
            "temp_password": "Temporal123",
        },
    )
    assert result.status_code == 201
    user_id = result.json()["id"]
    login = client.post("/api/auth/login", json={"email": email, "password": "Temporal123"})
    desk = {"Authorization": "Bearer " + login.json()["access_token"]}
    result = client.post(
        "/api/auth/change-password",
        headers=desk,
        json={
            "current_password": "Temporal123",
            "password": "NuevaClave123",
        },
    )
    assert result.status_code == 200
    login = client.post("/api/auth/login", json={"email": email, "password": "NuevaClave123"})
    desk = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert (
        client.post("/api/plans", headers=desk, json={"name": "Plan", "price": "1"}).status_code
        == 403
    )

    headers = {**desk, "Idempotency-Key": str(uuid4())}
    body = {"member_id": member["id"], "plan_id": plan["id"], "method": "EFECTIVO"}
    blocked = client.post("/api/payments", headers=headers, json=body)
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "SHIFT_REQUIRED"
    opened = client.post("/api/shifts", headers=desk, json={"opening_cash": "1000.00"})
    assert opened.status_code == 201
    assert client.post("/api/shifts", headers=desk, json={"opening_cash": "0"}).status_code == 409
    result = client.post("/api/payments", headers=headers, json=body)
    assert result.status_code == 201
    engine = create_database_engine()
    try:
        with Session(engine) as db:
            payment = db.get(Payment, result.json()["id"])
            assert payment.user_id == user_id
            assert payment.shift_id == opened.json()["id"]
    finally:
        engine.dispose()
