from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.security import is_adult


class InterestOut(BaseModel):
    id: str
    name: str
    category: str


class ProfilePhotoOut(BaseModel):
    id: str
    url: str
    caption: Optional[str] = None
    display_order: int


class ProfilePromptInput(BaseModel):
    question: str = Field(min_length=5, max_length=200)
    answer: str = Field(min_length=5, max_length=500)
    display_order: int = 0


class ProfilePromptOut(BaseModel):
    id: str
    question: str
    answer: str
    display_order: int


class ProfileUpsertRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=80)
    date_of_birth: Optional[date] = None
    bio: str = Field(default="", max_length=500)
    gender: str = Field(min_length=2, max_length=40)
    pronouns: Optional[str] = Field(default=None, max_length=32)
    interested_in: str = Field(default="everyone", min_length=2, max_length=40)
    location: str = Field(min_length=2, max_length=120)
    hometown: Optional[str] = Field(default=None, max_length=100)
    height_cm: Optional[int] = Field(default=None, ge=120, le=230)
    education_level: Optional[str] = Field(default=None, max_length=80)
    languages: Optional[str] = Field(default=None, max_length=160)
    drinking: Optional[str] = Field(default=None, max_length=32)
    smoking: Optional[str] = Field(default=None, max_length=32)
    exercise: Optional[str] = Field(default=None, max_length=32)
    pets: Optional[str] = Field(default=None, max_length=60)
    family_plans: Optional[str] = Field(default=None, max_length=60)
    approximate_latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    approximate_longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    location_sharing_consent: bool = False
    relationship_intention: str = Field(min_length=2, max_length=60)
    occupation_or_college: Optional[str] = Field(default=None, max_length=120)
    preferred_age_min: int = Field(default=20, ge=18, le=80)
    preferred_age_max: int = Field(default=30, ge=18, le=80)
    preferred_max_distance_km: int = Field(default=50, ge=1, le=500)
    interest_names: List[str] = Field(default_factory=list, max_length=12)
    prompts: List[ProfilePromptInput] = Field(default_factory=list, max_length=4)
    onboarding_completed: bool = True

    @field_validator("date_of_birth")
    @classmethod
    def check_adult_dob(cls, v: Optional[date]) -> Optional[date]:
        if v is not None and not is_adult(v):
            raise ValueError("Members must be at least 18 years old.")
        return v

    @model_validator(mode="after")
    def validate_age_range(self):
        if self.preferred_age_max < self.preferred_age_min:
            raise ValueError("preferred_age_max must be greater than or equal to preferred_age_min.")
        return self


class ProfilePublicOut(BaseModel):
    user_id: str
    display_name: str
    age: int
    bio: str
    gender: str
    pronouns: Optional[str] = None
    interested_in: str
    location: str
    hometown: Optional[str] = None
    height_cm: Optional[int] = None
    education_level: Optional[str] = None
    languages: Optional[str] = None
    drinking: Optional[str] = None
    smoking: Optional[str] = None
    exercise: Optional[str] = None
    pets: Optional[str] = None
    family_plans: Optional[str] = None
    approximate_distance_km: Optional[float] = None
    location_sharing_consent: bool
    relationship_intention: str
    occupation_or_college: Optional[str] = None
    photos: List[ProfilePhotoOut]
    prompts: List[ProfilePromptOut]
    interests: List[InterestOut]
    compatibility_reasons: List[str] = Field(default_factory=list)


class MeProfileOut(ProfilePublicOut):
    date_of_birth: date
    preferred_age_min: int
    preferred_age_max: int
    preferred_max_distance_km: int
    onboarding_completed: bool
    updated_at: datetime


class LocationConsentUpdate(BaseModel):
    location_sharing_consent: bool


class PhotoReorderRequest(BaseModel):
    photo_ids: List[str]
