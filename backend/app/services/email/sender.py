"""Envío por SMTP."""

import smtplib
import ssl
from email.message import EmailMessage
from typing import Protocol

from .config import EmailConfig


class Sender(Protocol):
    def send(self, message: EmailMessage) -> None: ...


class SmtpSender:
    """Abre una conexión por mensaje. Alcanza para el volumen de un gimnasio."""

    def __init__(self, config: EmailConfig):
        self._config = config

    def send(self, message: EmailMessage) -> None:
        cfg = self._config

        if cfg.security == "ssl":
            client = smtplib.SMTP_SSL(
                cfg.host,
                cfg.port,
                timeout=cfg.timeout,
                context=ssl.create_default_context(),
            )
        else:
            client = smtplib.SMTP(cfg.host, cfg.port, timeout=cfg.timeout)

        with client:
            if cfg.security == "starttls":
                client.starttls(context=ssl.create_default_context())
            if cfg.user:
                client.login(cfg.user, cfg.password)
            client.send_message(message)
