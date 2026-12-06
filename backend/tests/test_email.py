from datetime import datetime
from decimal import Decimal
from email.message import EmailMessage

import pytest

from app.services.email import EmailConfig, EmailService
from app.services.email.renderer import TemplateRenderer, fecha, fecha_hora, money


class FakeSender:
    def __init__(self, error: Exception | None = None):
        self.sent: list[EmailMessage] = []
        self._error = error

    def send(self, message: EmailMessage) -> None:
        if self._error:
            raise self._error
        self.sent.append(message)


@pytest.fixture
def config():
    return EmailConfig(frontend_url="https://app.gymdeal.test")


def make_service(config, sender=None):
    sender = sender or FakeSender()
    return EmailService(config, sender=sender), sender


def body_parts(message: EmailMessage) -> tuple[str, str]:
    text = message.get_body(preferencelist=("plain",)).get_content()
    html = message.get_body(preferencelist=("html",)).get_content()
    return text, html


# ---- Filtros ---------------------------------------------------------------


def test_money_formatea_pesos_dominicanos():
    assert money(1500) == "RD$ 1,500.00"
    assert money(Decimal("2499.5")) == "RD$ 2,499.50"
    assert money("800", "USD") == "USD 800.00"


def test_fecha_en_espanol():
    assert fecha(datetime(2026, 12, 5)) == "5 de diciembre de 2026"
    assert fecha_hora(datetime(2026, 12, 5, 16, 33)) == "5 de diciembre de 2026 · 16:33"


# ---- Plantillas ------------------------------------------------------------


def test_plantillas_escapan_html_y_no_dejan_variables_sin_resolver():
    renderer = TemplateRenderer()
    html, text = renderer.render(
        "verify_email",
        gym_name="<script>alert(1)</script>",
        owner_name="Ana",
        verify_url="https://x.test/v?token=a&b=c",
        expires_hours=24,
    )
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "{{" not in html and "{{" not in text


def test_variable_faltante_es_un_error():
    from jinja2 import UndefinedError

    with pytest.raises(UndefinedError):
        TemplateRenderer().render("verify_email", gym_name="Gym")


# ---- Servicio --------------------------------------------------------------


def test_verificacion_arma_el_enlace_y_el_mensaje(config):
    service, sender = make_service(config)

    result = service.send_verification(
        "dueno@gym.test", gym_name="Iron Club", owner_name="María", token="a b/c"
    )

    assert result.ok
    (message,) = sender.sent
    assert message["To"] == "dueno@gym.test"
    assert message["Subject"] == "Confirma tu correo en GymDeal"
    assert "GymDeal" in message["From"]
    text, html = body_parts(message)
    link = "https://app.gymdeal.test/verificar-correo?token=a%20b%2Fc"
    assert link in text
    assert link in html
    assert "24 horas" in text


@pytest.mark.parametrize(
    ("method", "reference"), [("Efectivo", None), ("Transferencia", "Banco X")]
)
def test_comprobante_muestra_monto_y_vigencia(config, method, reference):
    service, sender = make_service(config)

    result = service.send_payment_receipt(
        "socio@mail.test",
        gym_name="Iron Club",
        member_name="Carlos",
        receipt_number="0042",
        paid_at=datetime(2026, 12, 5, 16, 33),
        plan_name="Mensual",
        amount=1500,
        method=method,
        reference=reference,
        valid_until=datetime(2027, 1, 4),
    )

    assert result.ok
    message = sender.sent[0]
    assert "0042" in message["Subject"]
    text, html = body_parts(message)
    for part in (html, text):
        assert ("Referencia" in part) == bool(reference)
        if reference:
            assert reference in part
    for fragment in ("RD$ 1,500.00", "Mensual", method, "4 de enero de 2027"):
        assert fragment in html
        assert fragment in text


def test_si_el_smtp_falla_no_lanza_y_reporta_el_error(config):
    service, _ = make_service(config, FakeSender(error=ConnectionRefusedError("sin SMTP")))

    result = service.send_payment_receipt(
        "socio@mail.test",
        gym_name="Iron Club",
        member_name="Carlos",
        receipt_number="0042",
        paid_at=datetime(2026, 12, 5, 16, 33),
        plan_name="Mensual",
        amount=1500,
        method="Efectivo",
        valid_until=datetime(2027, 1, 4),
    )

    assert not result.ok
    assert "sin SMTP" in result.error


def test_destinatario_con_salto_de_linea_se_rechaza_sin_enviar(config):
    service, sender = make_service(config)

    result = service.send_verification(
        "a@x.test\nBcc: otro@x.test", gym_name="G", owner_name="O", token="t"
    )

    assert not result.ok
    assert sender.sent == []


def test_nombre_del_gimnasio_con_saltos_no_rompe_el_asunto(config):
    service, sender = make_service(config)

    result = service.send_payment_receipt(
        "socio@gym.test", gym_name="Iron\nClub", member_name="Luis", receipt_number="1",
        paid_at=datetime.now(), plan_name="Mensual", amount=100, method="Efectivo",
        valid_until=datetime.now(),
    )

    assert result.ok
    assert sender.sent[0]["Subject"] == "Comprobante de pago 1 · Iron Club"


# ---- Configuración ---------------------------------------------------------


def test_config_desde_entorno():
    cfg = EmailConfig.from_env(
        {
            "SMTP_HOST": "smtp.mailtrap.io",
            "SMTP_PORT": "2525",
            "SMTP_SECURITY": "STARTTLS",
            "FRONTEND_URL": "https://app.gymdeal.test/",
        }
    )
    assert (cfg.host, cfg.port, cfg.security) == ("smtp.mailtrap.io", 2525, "starttls")
    assert cfg.frontend_url == "https://app.gymdeal.test"


def test_config_rechaza_seguridad_invalida():
    with pytest.raises(ValueError):
        EmailConfig.from_env({"SMTP_SECURITY": "tls13"})
