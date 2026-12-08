import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from alembic import command
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.api.dependencies import get_email_service
from app.core.db import create_database_engine
from app.main import create_app
from app.services.email import EmailConfig, EmailService

BACKEND = Path(__file__).resolve().parents[1]


def test_single_head_upgrade_downgrade_upgrade(database):
    assert ScriptDirectory.from_config(database).get_heads() == ["0005"]
    engine = create_database_engine()
    try:
        expected = {"gyms", "users", "email_verifications", "members"}
        expected.update({"plans", "shifts", "payments"})
        assert expected <= set(inspect(engine).get_table_names())
        command.downgrade(database, "base")
        assert expected.isdisjoint(inspect(engine).get_table_names())
        command.upgrade(database, "head")
        assert expected <= set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


class RecordingSender:
    def __init__(self):
        self.messages = []

    def send(self, message):
        self.messages.append(message)


def register_and_log_in(client, sender, name):
    email = f"{name}@example.com"
    password = "PruebaCuenta42"
    result = client.post(
        "/api/auth/register",
        json={
            "gym_name": name,
            "full_name": "Ana Pérez",
            "email": email,
            "phone": "8095550123",
            "password": password,
        },
    )
    assert result.status_code == 201, result.text
    message = sender.messages[-1]
    assert message["To"] == email
    html = message.get_body(preferencelist=("html",)).get_content()
    link = re.search(r'href="([^"]+/verificar-correo\?token=[^"]+)"', html)[1]
    assert link in message.get_body(preferencelist=("plain",)).get_content()
    token = parse_qs(urlsplit(link).query)["token"][0]
    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 200
    login = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return {"Authorization": "Bearer " + login.json()["access_token"]}


def test_health_verification_login_and_member_isolation(database):
    app = create_app()
    sender = RecordingSender()
    service = EmailService(EmailConfig(), sender=sender)
    app.dependency_overrides[get_email_service] = lambda: service
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        owner = register_and_log_in(client, sender, "norte")
        other = register_and_log_in(client, sender, "sur")
        assert client.get("/api/auth/me", headers=owner).json()["gym_name"] == "norte"
        member = client.post(
            "/api/members",
            headers=owner,
            json={
                "full_name": "Rosa Pérez",
                "document": "001-0000000-0",
                "phone": "8095550199",
                "email": "rosa@example.com",
            },
        )
        assert member.status_code == 201, member.text
        path = f"/api/members/{member.json()['id']}"
        assert client.get(path, headers=owner).status_code == 200
        assert client.get(path, headers=other).status_code == 404
        assert client.get("/api/members", headers=other).json() == {"items": [], "total": 0}


def test_reception_lifecycle_password_and_cross_gym_access(database):
    app = create_app()
    sender = RecordingSender()
    app.dependency_overrides[get_email_service] = lambda: EmailService(EmailConfig(), sender=sender)
    with TestClient(app) as client:
        owner = register_and_log_in(client, sender, "owner")
        other = register_and_log_in(client, sender, "other")
        data = {"name": "Recepción", "email": "desk@example.com", "temp_password": "Temporal123"}
        created = client.post("/api/staff", json=data, headers=owner)
        assert created.status_code == 201, created.text
        staff_id = created.json()["id"]
        login = client.post(
            "/api/auth/login", json={"email": data["email"], "password": data["temp_password"]}
        )
        desk = {"Authorization": "Bearer " + login.json()["access_token"]}
        assert client.get("/api/members", headers=desk).status_code == 403
        assert client.get("/api/staff", headers=desk).status_code == 403
        changed = client.post(
            "/api/auth/change-password",
            headers=desk,
            json={"current_password": "Temporal123", "password": "NuevaClave123"},
        )
        assert changed.status_code == 200
        assert client.get("/api/auth/me", headers=desk).status_code == 401
        login = client.post(
            "/api/auth/login", json={"email": data["email"], "password": "NuevaClave123"}
        )
        desk = {"Authorization": "Bearer " + login.json()["access_token"]}
        assert client.get("/api/members", headers=desk).status_code == 200
        created_member = client.post("/api/members", headers=desk, json={
            "full_name": "José Pérez", "document": "001-0000000-0",
            "email": "socio@example.com", "phone": "8095550111",
        })
        assert created_member.status_code == 201
        found = client.get("/api/members", headers=desk, params={"q": "jose perez"}).json()
        assert found["items"][0]["id"] == created_member.json()["id"]
        assert client.get("/api/staff", headers=desk).status_code == 403
        assert (
            client.patch(
                f"/api/staff/{staff_id}/active", headers=other, json={"active": False}
            ).status_code
            == 404
        )
        assert (
            client.patch(
                f"/api/staff/{staff_id}/active", headers=owner, json={"active": False}
            ).status_code
            == 200
        )
        assert client.get("/api/members", headers=desk).status_code == 401
        assert (
            client.patch(
                f"/api/staff/{staff_id}/active", headers=owner, json={"active": True}
            ).status_code
            == 200
        )
        assert client.get("/api/members", headers=desk).status_code == 401
        for index in (2, 3):
            response = client.post(
                "/api/staff", headers=owner, json={**data, "email": f"desk{index}@example.com"}
            )
            assert response.status_code == (201 if index == 2 else 409)
        reactivated_login = client.post(
            "/api/auth/login",
            json={"email": data["email"], "password": "NuevaClave123"},
        )
        assert reactivated_login.status_code == 200
        reactivated = {
            "Authorization": "Bearer " + reactivated_login.json()["access_token"]
        }
        assert client.get("/api/members", headers=reactivated).status_code == 200
        self_id = client.get("/api/auth/me", headers=owner).json()["id"]
        assert (
            client.patch(
                f"/api/staff/{self_id}/active", headers=owner, json={"active": False}
            ).status_code
            == 403
        )
