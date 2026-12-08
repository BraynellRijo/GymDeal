"""Datos de demostración: dos gimnasios para probar el aislamiento y los dos roles.

    python -m scripts.seed          (desde backend/, con el entorno virtual activo)

Es seguro repetirlo: si el usuario ya existe no lo duplica.
"""

import os
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import create_database_engine
from app.core.normalize import document_key, search_key
from app.core.security import hash_password
from app.modules.identity.models import ROLE_OWNER, ROLE_RECEPTION, Gym, User
from app.modules.members.models import Member
from app.modules.members.service import _new_code
from app.modules.members.status import _tz

DEMO = [
    (
        "Power Gym",
        "809-555-0101",
        [
            ("Marta Peña", "dueno@powergym.do", ROLE_OWNER),
            ("Ana Rosario", "ana@powergym.do", ROLE_RECEPTION),
        ],
    ),
    ("Iron House", "809-555-0202", [("Luis Batista", "dueno@ironhouse.do", ROLE_OWNER)]),
]

# (nombre, documento, días hasta el vencimiento; None = nunca ha pagado). Cubre los tres colores
# del semáforo.
MEMBERS = [
    ("José Pérez", "001-0000001-1", 20),
    ("María Gómez", "001-0000002-2", 9),
    ("Carlos Díaz", "001-0000003-3", 3),
    ("Ana Lugo", "001-0000004-4", 0),
    ("Pedro Ramírez", "001-0000005-5", -6),
    ("Luisa Santos", "001-0000006-6", None),
]


def _members(db, gym) -> None:
    if db.scalar(select(Member).where(Member.gym_id == gym.id)):
        return
    today = datetime.now(_tz()).date()
    for name, doc, days in MEMBERS:
        exp = (
            None
            if days is None
            else datetime.combine(
                today + timedelta(days=days),
                datetime.max.time().replace(microsecond=0),
                tzinfo=_tz(),
            )
        )
        slug = search_key(name).replace(" ", ".")
        db.add(
            Member(
                gym_id=gym.id,
                full_name=name,
                search_name=search_key(name),
                document=doc,
                document_key=document_key(doc),
                email=f"{slug}@mail.com",
                phone="809-555-0000",
                checkin_code=_new_code(),
                membership_expires_at=exp,
            )
        )


def main() -> None:
    password = os.environ["DEMO_PASSWORD"]
    with Session(create_database_engine()) as db:
        for gym_name, phone, users in DEMO:
            gym = db.scalar(select(Gym).where(Gym.name == gym_name)) or Gym(
                name=gym_name, phone=phone
            )
            db.add(gym)
            db.flush()
            for name, email, role in users:
                if db.scalar(select(User).where(User.email == email)):
                    continue
                db.add(
                    User(
                        gym_id=gym.id,
                        name=name,
                        email=email,
                        role=role,
                        email_confirmed=True,
                        password_hash=hash_password(password),
                    )
                )
            if gym_name == "Power Gym":
                _members(db, gym)
        db.commit()
    print("Cuentas de demostración disponibles.")
    for _, _, users in DEMO:
        for _, email, role in users:
            print(f"  {role:<9} {email}")


if __name__ == "__main__":
    main()
