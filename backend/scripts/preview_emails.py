"""Genera las plantillas con datos de ejemplo en backend/email_previews/.

Uso, desde la carpeta backend:
    python -m scripts.preview_emails

Abre los .html en el navegador para revisar el diseño sin enviar nada.
"""

from datetime import datetime
from pathlib import Path

from app.services.email.renderer import TemplateRenderer

OUT_DIR = Path(__file__).resolve().parent.parent / "email_previews"

SAMPLES = {
    "verify_email": {
        "gym_name": "Iron Club Santiago",
        "owner_name": "María Fernández",
        "verify_url": "http://localhost:5173/verificar-correo?token=Zx9kQ2mT7vLpA4",
        "expires_hours": 24,
    },
    "payment_receipt": {
        "gym_name": "Iron Club Santiago",
        "member_name": "Carlos Reyes",
        "receipt_number": "0042",
        "paid_at": datetime(2026, 12, 5, 16, 33),
        "plan_name": "Mensual",
        "amount": 1500,
        "currency": "DOP",
        "method": "Transferencia",
        "reference": "Banco de ejemplo · 0042",
        "valid_until": datetime(2027, 1, 4),
    },
}


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    renderer = TemplateRenderer()
    for name, context in SAMPLES.items():
        html, text = renderer.render(name, **context)
        (OUT_DIR / f"{name}.html").write_text(html, encoding="utf-8")
        (OUT_DIR / f"{name}.txt").write_text(text, encoding="utf-8")
        print(f"ok  email_previews/{name}.html")


if __name__ == "__main__":
    main()
