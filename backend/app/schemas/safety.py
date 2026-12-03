from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class BlockCreateRequest(BaseModel):
    blocked_user_id: str


class BlockedUserOut(BaseModel):
    user_id: str
    display_name: str
    location: str
    blocked_at: datetime


class ReportCreateRequest(BaseModel):
    reported_user_id: str
    context_type: Literal["profile", "conversation", "activity", "general"] = "general"
    context_id: Optional[str] = None
    reason: str = Field(min_length=3, max_length=80)
    description: str = Field(min_length=10, max_length=1000)


class ReportOut(BaseModel):
    id: str
    reported_user_id: str
    context_type: str
    reason: str
    status: str
    created_at: datetime
