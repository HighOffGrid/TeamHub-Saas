from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

COMMON_PASSWORDS = frozenset(
    {
        "12345678",
        "123456789",
        "1234567890",
        "11111111",
        "password",
        "password1",
        "qwertyui",
        "qwerty123",
        "abc12345",
        "iloveyou",
        "admin123",
        "letmein1",
    }
)


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()

    @model_validator(mode="after")
    def validate_password_strength(self):
        password = self.password
        lowered = password.lower()

        if len(set(password)) == 1:
            ...
            raise ValueError("Password must not be a single repeated character")

        if lowered in COMMON_PASSWORDS:
            raise ValueError("Password is too common")

        local_part = str(self.email).split("@")[0].lower()
        if len(local_part) >= 4 and local_part in lowered:
            raise ValueError("Password must not contain the email name")

        return self


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class UserOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
