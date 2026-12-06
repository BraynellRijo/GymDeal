"""Render de plantillas HTML y texto con Jinja2."""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

TEMPLATES_DIR = Path(__file__).parent / "templates"

MESES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)  # fmt: skip

SIMBOLOS = {"DOP": "RD$"}


def money(amount: Decimal | int | float | str, currency: str = "DOP") -> str:
    """1500 -> 'RD$ 1,500.00'."""
    value = Decimal(str(amount))
    symbol = SIMBOLOS.get(currency, currency)
    return f"{symbol} {value:,.2f}"


def fecha(value: date | datetime) -> str:
    """2026-12-05 -> '5 de diciembre de 2026'."""
    return f"{value.day} de {MESES[value.month - 1]} de {value.year}"


def fecha_hora(value: datetime) -> str:
    """Fecha con hora de 24 h. El llamador entrega la hora ya en zona local."""
    return f"{fecha(value)} · {value:%H:%M}"


class TemplateRenderer:
    def __init__(self, templates_dir: Path = TEMPLATES_DIR):
        self._env = Environment(
            loader=FileSystemLoader(templates_dir),
            # Escapa HTML; los .txt se dejan tal cual.
            autoescape=select_autoescape(enabled_extensions=("html",)),
            # Una variable que falta es un error, no un correo con huecos.
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self._env.filters.update(money=money, fecha=fecha, fecha_hora=fecha_hora)

    def render(self, template: str, /, **context) -> tuple[str, str]:
        """Devuelve (html, texto) de la plantilla `template`.

        El nombre va como parámetro posicional para no chocar con variables
        del contexto que también se llamen `name`.
        """
        html = self._env.get_template(f"{template}.html").render(**context)
        text = self._env.get_template(f"{template}.txt").render(**context)
        return html, text
