from pydantic import BaseModel, ConfigDict, Field, field_validator
import re

class RegisterInput(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=80)
    member_type: str = Field(default="professional", max_length=20)
    ref: str | None = Field(default=None, max_length=32)

    @field_validator("member_type")
    @classmethod
    def valid_member_type(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"professional", "learner", "both"}:
            raise ValueError("Choose professional, learner or both")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address")
        return value

class LoginInput(BaseModel):
    email: str
    password: str
    otp: str | None = None

class TokenOutput(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserOutput(BaseModel):
    id: int
    email: str
    model_config = ConfigDict(from_attributes=True)
