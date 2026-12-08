from pydantic import BaseModel, Field, model_validator

from app.core.normalize import NormalizedEmail, Password, Phone, RequiredText


class LoginIn(BaseModel):
    email: NormalizedEmail
    password: str = Field(min_length=1, max_length=200)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MeOut(BaseModel):
    must_change_password: bool
    id: int
    name: str
    email: str
    role: str
    gym_id: int
    gym_name: str


class RegisterIn(BaseModel):
    gym_name: RequiredText = Field(max_length=120)
    full_name: RequiredText = Field(max_length=120)
    email: NormalizedEmail
    phone: Phone
    password: Password = Field(max_length=200)


class RegisterOut(BaseModel):
    email: str
    message: str


class VerifyIn(BaseModel):
    token: str = Field(min_length=1, max_length=200)


class ResendIn(BaseModel):
    email: NormalizedEmail | None = None
    token: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _one(self):
        if not self.email and not self.token:
            raise ValueError("Indica el correo o el enlace.")
        return self


class MessageOut(BaseModel):
    message: str

class ReceptionistIn(BaseModel):
    name: RequiredText = Field(max_length=120)
    email: NormalizedEmail
    temp_password: Password = Field(max_length=200)


class StaffOut(BaseModel):
    model_config = {"from_attributes": True}
    id: int
    name: str
    email: str
    role: str
    is_active: bool
    must_change_password: bool


class ActiveIn(BaseModel):
    active: bool


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    password: Password = Field(max_length=200)
