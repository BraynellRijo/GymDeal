from pydantic import BaseModel, Field, model_validator

from app.core.normalize import NormalizedEmail, Password, Phone, RequiredText


class LoginIn(BaseModel):
    email: NormalizedEmail
    password: str = Field(min_length=1, max_length=200)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MeOut(BaseModel):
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
