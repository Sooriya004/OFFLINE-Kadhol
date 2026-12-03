from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.security import is_adult


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=80)
    date_of_birth: date
    gender: str = Field(min_length=2, max_length=40)
    accepted_terms: bool
    accepted_privacy: bool

    @field_validator("date_of_birth")
    @classmethod
    def check_adult(cls, v: date) -> date:
        if not is_adult(v):
            raise ValueError("You must be at least 18 years old to join OFFLINE.")
        return v

    @field_validator("accepted_terms", "accepted_privacy")
    @classmethod
    def check_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Explicit consent to Terms of Service and Privacy Policy is required.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserSummary(BaseModel):
    id: str
    email: EmailStr
    age_verified_18_plus: bool
    onboarding_completed: bool
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


class DeleteAccountRequest(BaseModel):
    confirm_text: str = Field(description="Must equal DELETE")
