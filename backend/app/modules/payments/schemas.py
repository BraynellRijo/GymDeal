from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

from app.core.normalize import RequiredText
from app.modules.members.status import local_today


class PlanIn(BaseModel):
    name: RequiredText = Field(max_length=120)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class PlanOut(PlanIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    duration_days: Literal[30] = 30


class ShiftIn(BaseModel):
    opening_cash: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class ShiftOut(ShiftIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    opened_at: datetime


class PaymentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    member_id: int = Field(gt=0)
    plan_id: int = Field(gt=0)
    method: Literal["EFECTIVO", "TRANSFERENCIA"]
    reference: str | None = Field(default=None, max_length=50)

    @field_validator("reference", mode="before")
    @classmethod
    def trim_reference(cls, value):
        return value.strip() or None if isinstance(value, str) else value


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    member_id: int
    plan_id: int
    plan_name: str
    amount: Decimal
    method: str
    reference: str | None
    paid_at: datetime
    valid_until: datetime
    receipt_status: str

    @computed_field
    @property
    def valid_through(self) -> date:
        return local_today(self.valid_until)
