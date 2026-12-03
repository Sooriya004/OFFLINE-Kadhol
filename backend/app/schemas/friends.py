from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ActivityCreatorOut(BaseModel):
    user_id: str
    display_name: str
    age: int
    location: str
    occupation_or_college: Optional[str] = None
    avatar_url: Optional[str] = None


class ActivityParticipantOut(BaseModel):
    id: str
    user_id: str
    display_name: str
    location: str
    avatar_url: Optional[str] = None
    status: str
    intro_note: Optional[str] = None
    created_at: datetime


class ActivityPostCreate(BaseModel):
    title: str = Field(min_length=5, max_length=120)
    description: str = Field(min_length=10, max_length=1000)
    activity_type: str = Field(min_length=2, max_length=50)
    location: str = Field(min_length=2, max_length=120)
    event_time: datetime
    max_participants: int = Field(default=6, ge=2, le=50)
    format_preference: Literal["group", "one_to_one"] = "group"
    visibility: Literal["public", "chennai_verified"] = "public"


class ActivityPostOut(BaseModel):
    id: str
    creator: ActivityCreatorOut
    title: str
    description: str
    activity_type: str
    location: str
    event_time: datetime
    max_participants: int
    current_participants_count: int
    format_preference: str
    visibility: str
    status: str
    my_participation_status: Optional[str] = None
    participants: List[ActivityParticipantOut] = Field(default_factory=list)
    created_at: datetime


class ActivityJoinRequest(BaseModel):
    intro_note: Optional[str] = Field(default=None, max_length=240)


class ActivityDecisionRequest(BaseModel):
    decision: Literal["accepted", "rejected"]
