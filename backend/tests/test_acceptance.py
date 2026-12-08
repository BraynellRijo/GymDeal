import re
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_email_service
from app.core.db import create_database_engine
from app.main import create_app
from app.models.base import utcnow
from app.modules.identity.models import EmailVerification, Gym, User
from app.services.email import EmailConfig, EmailService
from tests.test_integration import RecordingSender, register_and_log_in


@pytest.fixture
def application(database):
    app = create_app()
    sender = RecordingSender()
    app.dependency_overrides[get_email_service] = lambda: EmailService(EmailConfig(), sender=sender)
    with TestClient(app) as client:
        yield app, client, sender


def token(sender):
    html = sender.messages[-1].get_body(preferencelist=("html",)).get_content()
    link = re.search(r'href="([^"]+/verificar-correo\?token=[^"]+)"', html)[1]
    return parse_qs(urlsplit(link).query)["token"][0]


def registration(email="ana@example.com"):
    return dict(
        gym_name="Power Gym",
        full_name="Ana Pérez",
        email=email,
        phone="8095550123",
        password="PruebaCuenta42",
    )


def test_registration_duplicate_normalized_email_is_atomic(application):
    _, client, _ = application
    assert client.post("/api/auth/register", json=registration()).status_code == 201
    assert (
        client.post("/api/auth/register", json=registration(" Ana@Example.com ")).status_code == 409
    )
    engine = create_database_engine()
    try:
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(Gym)) == 1
            assert session.scalar(select(func.count()).select_from(User)) == 1
        assert (
            client.post("/api/auth/register", json=registration("other@example.com")).status_code
            == 201
        )
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("gym_name", ""),
        ("full_name", ""),
        ("email", ""),
        ("phone", ""),
        ("password", ""),
        ("email", "juan@"),
        ("phone", "abc"),
        ("phone", "12"),
        ("password", "Corta1"),
        ("password", "sinmayuscula1"),
        ("password", "SinNumero"),
    ],
)
def test_registration_fields_formats_password(application, field, value):
    _, client, sender = application
    assert (
        client.post("/api/auth/register", json={**registration(), field: value}).status_code == 422
    )
    assert sender.messages == []


def test_unconfirmed_login_resend_invalidates_previous_and_used_link(application):
    _, client, sender = application
    client.post("/api/auth/register", json=registration())
    old = token(sender)
    login = {"email": "ana@example.com", "password": "PruebaCuenta42"}
    assert client.post("/api/auth/login", json=login).status_code == 403
    assert (
        client.post("/api/auth/resend-verification", json={"email": login["email"]}).status_code
        == 200
    )
    new = token(sender)
    assert old != new
    assert (
        client.post("/api/auth/verify-email", json={"token": old}).json()["error"]["code"]
        == "VERIFICATION_REPLACED"
    )
    assert client.post("/api/auth/verify-email", json={"token": new}).status_code == 200
    assert (
        client.post("/api/auth/verify-email", json={"token": new}).json()["error"]["code"]
        == "VERIFICATION_USED"
    )
    assert client.post("/api/auth/login", json=login).status_code == 200


def test_expired_and_invalid_link_and_generic_login(application):
    _, client, sender = application
    client.post("/api/auth/register", json=registration())
    link_token = token(sender)
    engine = create_database_engine()
    try:
        with Session(engine) as session:
            row = session.scalar(select(EmailVerification))
            row.expires_at = utcnow() - timedelta(seconds=1)
            session.commit()
    finally:
        engine.dispose()
    assert (
        client.post("/api/auth/verify-email", json={"token": link_token}).json()["error"]["code"]
        == "VERIFICATION_EXPIRED"
    )
    assert client.post("/api/auth/verify-email", json={"token": "inventado"}).status_code == 400
    responses = [
        client.post("/api/auth/login", json={"email": email, "password": "Incorrecta123"}).json()
        for email in ("ana@example.com", "absent@example.com")
    ]
    assert responses[0] == responses[1]


def test_concurrent_staff_creation_and_reactivation_respect_capacity(application):
    app, client, sender = application
    owner = register_and_log_in(client, sender, "owner")

    def create(index):
        with TestClient(app) as parallel:
            return parallel.post(
                "/api/staff",
                headers=owner,
                json={
                    "name": "Recepción",
                    "email": f"staff{index}@example.com",
                    "temp_password": "Temporal123",
                },
            )

    with ThreadPoolExecutor(max_workers=3) as pool:
        responses = list(pool.map(create, range(3)))
    assert sorted(r.status_code for r in responses) == [201, 201, 409]
    staff_id = next(r.json()["id"] for r in responses if r.status_code == 201)
    assert (
        client.patch(
            f"/api/staff/{staff_id}/active", headers=owner, json={"active": False}
        ).status_code
        == 200
    )
    assert create(4).status_code == 201
    assert (
        client.patch(
            f"/api/staff/{staff_id}/active", headers=owner, json={"active": True}
        ).status_code
        == 409
    )


def test_verification_is_single_use_under_concurrency(application):
    app, client, sender = application
    client.post("/api/auth/register", json=registration())
    value = token(sender)

    def verify(_):
        with TestClient(app) as parallel:
            return parallel.post("/api/auth/verify-email", json={"token": value}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(verify, range(2))) == [200, 400]


def test_members_duplicates_search_status_and_two_gyms(application, monkeypatch):
    from app.modules.members import service

    _, client, sender = application
    owner = register_and_log_in(client, sender, "north")
    other = register_and_log_in(client, sender, "south")
    values = {
        "full_name": "José Pérez",
        "document": "001-0000000-0",
        "email": "member@example.com",
        "phone": "8095550100",
    }
    first = client.post("/api/members", headers=owner, json=values)
    assert first.status_code == 201
    member = first.json()
    assert member["status"] == "ROJO" and member["plan_name"] is None
    assert member["membership_expires_at"] is None
    duplicate = client.post(
        "/api/members", headers=owner, json={**values, "document": " 00100000000 "}
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["existing"]["id"] == member["id"]
    assert client.post("/api/members", headers=other, json=values).status_code == 201
    for query in ("jose perez", "JOSÉ", " Pérez ", "00100000000", member["checkin_code"]):
        result = client.get("/api/members", headers=owner, params={"q": query}).json()
        assert result["total"] == 1
    assert client.get("/api/members", headers=owner, params={"q": "ausente"}).json()["total"] == 0
    for status, expected in (("VERDE", 0), ("AMARILLO", 0), ("ROJO", 1)):
        assert (
            client.get("/api/members", headers=owner, params={"status": status}).json()["total"]
            == expected
        )
    codes = iter([member["checkin_code"], "ZX2345"])
    monkeypatch.setattr(service, "_new_code", lambda: next(codes))
    second = client.post("/api/members", headers=owner, json={**values, "document": "passport"})
    assert second.status_code == 201 and second.json()["checkin_code"] == "ZX2345"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("full_name", ""),
        ("document", ""),
        ("email", ""),
        ("phone", ""),
        ("email", "bad@"),
        ("phone", "invalid"),
        ("phone", "123"),
    ],
)
def test_member_invalid_fields_do_not_persist(application, field, value):
    _, client, sender = application
    owner = register_and_log_in(client, sender, "owner")
    values = {
        "full_name": "Ana",
        "document": "12345",
        "email": "ana@example.com",
        "phone": "8095550100",
    }
    result = client.post("/api/members", headers=owner, json={**values, field: value})
    assert result.status_code == 422
    assert field in result.json()["error"]["fields"]
    assert client.get("/api/members", headers=owner).json()["total"] == 0


@pytest.mark.parametrize("field", ["name", "email", "temp_password"])
def test_staff_required_fields_are_rejected(application, field):
    _, client, sender = application
    owner = register_and_log_in(client, sender, "owner")
    result = client.post(
        "/api/staff",
        headers=owner,
        json={
            **{"name": "Ana", "email": "desk@example.com", "temp_password": "Temporal123"},
            field: "",
        },
    )
    assert result.status_code == 422
    assert field in result.json()["error"]["fields"]
    assert client.get("/api/staff", headers=owner).json() == []


def test_staff_duplicate_global_email_and_reception_mutations_denied(application):
    _, client, sender = application
    owner = register_and_log_in(client, sender, "owner")
    register_and_log_in(client, sender, "other")
    data = {"name": "Ana", "email": " Other@Example.com ", "temp_password": "Temporal123"}
    assert client.post("/api/staff", headers=owner, json=data).status_code == 409
    created = client.post("/api/staff", headers=owner, json={**data, "email": "desk@example.com"})
    assert created.status_code == 201
    login = client.post(
        "/api/auth/login", json={"email": "desk@example.com", "password": "Temporal123"}
    )
    desk = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert (
        client.post(
            "/api/staff", headers=desk, json={**data, "email": "another@example.com"}
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/staff/{created.json()['id']}/active", headers=desk, json={"active": False}
        ).status_code
        == 403
    )
    assert len(client.get("/api/staff", headers=owner).json()) == 1


def test_member_save_database_failure_rolls_back(application):
    from sqlalchemy import text

    app, client, sender = application
    owner = register_and_log_in(client, sender, "owner")
    engine = create_database_engine()
    try:
        with engine.begin() as db:
            db.execute(
                text("""
                CREATE FUNCTION reject_member() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN RAISE EXCEPTION 'fallo de guardado simulado'; END; $$;
            """)
            )
            db.execute(
                text("""
                CREATE TRIGGER reject_member_insert BEFORE INSERT ON members
                FOR EACH ROW EXECUTE FUNCTION reject_member();
            """)
            )
        with TestClient(app, raise_server_exceptions=False) as failing:
            result = failing.post(
                "/api/members",
                headers=owner,
                json={
                    "full_name": "Ana",
                    "document": "123",
                    "email": "ana@example.com",
                    "phone": "8095550100",
                },
            )
            assert result.status_code == 500
        assert client.get("/api/members", headers=owner).json()["total"] == 0
    finally:
        engine.dispose()


def test_concurrent_password_changes_revoke_old_session(application):
    app, client, sender = application
    owner = register_and_log_in(client, sender, "owner")
    data = {"name": "Ana", "email": "desk@example.com", "temp_password": "Temporal123"}
    assert client.post("/api/staff", headers=owner, json=data).status_code == 201
    login = client.post("/api/auth/login", json={"email": data["email"], "password": "Temporal123"})
    desk = {"Authorization": "Bearer " + login.json()["access_token"]}

    def change(index):
        with TestClient(app) as parallel:
            return parallel.post(
                "/api/auth/change-password",
                headers=desk,
                json={"current_password": "Temporal123", "password": f"NuevaClave{index}123"},
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(change, range(2))) == [200, 401]
    assert client.get("/api/auth/me", headers=desk).status_code == 401
