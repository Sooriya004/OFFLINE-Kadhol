from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from app.schemas.profile import ProfilePublicOut


class InterviewMessage(BaseModel):
    role: str  # "assistant" | "user"
    content: str
    created_at: datetime


class AIInterviewOut(BaseModel):
    id: str
    status: str
    turn_count: int
    transcript: List[InterviewMessage]
    summary_narrative: Optional[str] = None
    extracted_traits: Dict = Field(default_factory=dict)
    updated_at: datetime


class InterviewReplyRequest(BaseModel):
    message: str = Field(min_length=2, max_length=1500)


class WeeklyAIMatchOut(BaseModel):
    id: str
    matched_user: ProfilePublicOut
    compatibility_score: float
    frequency_headline: str
    reasons: List[str]
    status: str
    created_at: datetime
    next_eligible_at: datetime


class AIMatchDashboardOut(BaseModel):
    interview: Optional[AIInterviewOut] = None
    latest_match: Optional[WeeklyAIMatchOut] = None
    is_eligible_for_free_match: bool
    next_free_match_at: Optional[datetime] = None
    days_remaining: int = 0
