"""Envío de correos transaccionales (GYM-9). Credenciales y servidor, siempre por variables de entorno.

En desarrollo apunta al Mailpit del docker compose (SMTP 1025, bandeja en http://localhost:8025).
Un fallo de envío NUNCA rompe la operación de negocio: se registra y se devuelve False.
"""
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

log = logging.getLogger("gymdeal.mailer")
outbox: list[EmailMessage] = []  # solo se llena con ENV=test; las pruebas leen aquí los correos


def send_email(to: str, subject: str, body: str) -> bool:
    s = get_settings()
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = s.mail_from, to, subject
    msg.set_content(body)
    if s.env == "test":
        outbox.append(msg)
        return True
    try:
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=5) as smtp:
            smtp.send_message(msg)
        return True
    except Exception:
        log.exception("No se pudo enviar el correo a %s", to)
        return False