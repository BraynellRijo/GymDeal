"""Correos transaccionales de GymDeal.

Regla del producto: si el correo falla, la operación de negocio no se revierte.
Por eso ningún método lanza excepciones: devuelven un `SendResult` y registran
el error. Quien llama decide si avisa al usuario o reintenta.
"""

import logging
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from urllib.parse import quote

from .config import EmailConfig
from .renderer import TemplateRenderer
from .sender import Sender, SmtpSender

logger = logging.getLogger(__name__)

# Rutas del frontend a las que apuntan los enlaces de los correos.
VERIFY_PATH = "/verificar-correo"


@dataclass(frozen=True)
class SendResult:
    ok: bool
    error: str | None = None


def _single_line(value: str) -> str:
    """Evita saltos de línea en cabeceras (el nombre del gimnasio es texto libre)."""
    return " ".join(value.split())


class EmailService:
    def __init__(
        self,
        config: EmailConfig,
        sender: Sender | None = None,
        renderer: TemplateRenderer | None = None,
    ):
        self._config = config
        self._sender = sender or SmtpSender(config)
        self._renderer = renderer or TemplateRenderer()

    # ---- Correos -----------------------------------------------------------

    def send_verification(
        self,
        to: str,
        *,
        gym_name: str,
        owner_name: str,
        token: str,
        expires_hours: int = 24,
    ) -> SendResult:
        """Enlace para activar la cuenta del gimnasio."""
        verify_url = f"{self._config.frontend_url}{VERIFY_PATH}?token={quote(token, safe='')}"
        return self._send(
            to,
            subject="Confirma tu correo en GymDeal",
            template="verify_email",
            context={
                "gym_name": gym_name,
                "owner_name": owner_name,
                "verify_url": verify_url,
                "expires_hours": expires_hours,
            },
        )

    def send_payment_receipt(
        self,
        to: str,
        *,
        gym_name: str,
        member_name: str,
        receipt_number: str,
        paid_at: datetime,
        plan_name: str,
        amount: Decimal | int | float | str,
        method: str,
        valid_until: date | datetime,
        currency: str = "DOP",
        reference: str | None = None,
    ) -> SendResult:
        """Comprobante de un pago. `paid_at` debe venir en hora local del negocio."""
        return self._send(
            to,
            subject=f"Comprobante de pago {receipt_number} · {gym_name}",
            template="payment_receipt",
            context={
                "gym_name": gym_name,
                "member_name": member_name,
                "receipt_number": receipt_number,
                "paid_at": paid_at,
                "plan_name": plan_name,
                "amount": amount,
                "currency": currency,
                "method": method,
                "reference": reference,
                "valid_until": valid_until,
            },
        )

    # ---- Interno -----------------------------------------------------------

    def _send(self, to: str, *, subject: str, template: str, context: dict) -> SendResult:
        try:
            html, text = self._renderer.render(template, **context)
            message = self._build_message(to, subject, html, text)
            self._sender.send(message)
        except Exception as exc:  # el correo nunca debe romper la operación
            # Se registra solo la plantilla: el contexto puede traer contraseñas.
            logger.exception("No se pudo enviar el correo '%s'", template)
            return SendResult(ok=False, error=str(exc))
        return SendResult(ok=True)

    def _build_message(self, to: str, subject: str, html: str, text: str) -> EmailMessage:
        cfg = self._config
        message = EmailMessage()
        message["Subject"] = _single_line(subject)
        message["From"] = formataddr((cfg.from_name, cfg.mail_from))
        message["To"] = to
        message["Date"] = formatdate(localtime=True)
        message["Message-ID"] = make_msgid(domain=cfg.mail_from.rsplit("@", 1)[-1])
        message.set_content(text)
        message.add_alternative(html, subtype="html")
        return message
