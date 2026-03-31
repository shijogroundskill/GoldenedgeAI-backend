from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, model_validator


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MessageResponse(BaseModel):
    message: str


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=8, max_length=256)

    @model_validator(mode="after")
    def new_must_differ(self):
        if self.new_password == self.current_password:
            raise ValueError("New password must be different from the current password")
        return self


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=10, max_length=500)


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class UserPublic(BaseModel):
    id: str
    name: str
    username: str
    email: EmailStr
    email_verified: bool
    subscription_start: datetime | None = None
    subscription_end: datetime | None = None


# --- Admin ---


class AdminLoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class AdminCreateUserRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    username: str = Field(
        min_length=3,
        max_length=64,
        pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]*$",
    )
    email: EmailStr
    password: str = Field(min_length=8, max_length=256)
    subscription_start: datetime
    subscription_end: datetime

    @model_validator(mode="after")
    def end_after_start(self):
        if self.subscription_end <= self.subscription_start:
            raise ValueError("subscription_end must be after subscription_start")
        return self


class AdminUserRow(BaseModel):
    id: str
    name: str
    username: str
    email: EmailStr
    email_verified: bool
    subscription_start: datetime | None = None
    subscription_end: datetime | None = None
