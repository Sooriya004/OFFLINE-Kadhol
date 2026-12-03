from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

from app.schemas.profile import ProfilePublicOut


class LikeCreateRequest(BaseModel):
    receiver_id: str
    target_type: Literal["prompt", "photo", "profile"] = "prompt"
    target_id: Optional[str] = None
    target_preview: Optional[str] = Field(default=None, max_length=220)
    comment: str = Field(min_length=5, max_length=400)

    @field_validator("comment")
    @classmethod
    def validate_meaningful_comment(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if len(cleaned) < 5:
            raise ValueError("OFFLINE requires a thoughtful contextual comment (at least 5 characters).")
        return cleaned


class LikeOut(BaseModel):
    id: str
    sender_id: str
    receiver_id: str
    target_type: str
    target_id: Optional[str]
    target_preview: Optional[str]
    comment: str
    status: str
    created_at: datetime


class IncomingLikeOut(BaseModel):
    like: LikeOut
    sender_profile: ProfilePublicOut


class LikeRespondRequest(BaseModel):
    decision: Literal["accepted", "declined"]
    start_conversation: bool = True


class MatchBriefOut(BaseModel):
    id: str
    user1_id: str
    user2_id: str
    status: str
    created_at: datetime


class ConversationBriefOut(BaseModel):
    id: str
    match_id: str
    status: str
    created_at: datetime


class LikeRespondResponse(BaseModel):
    like: LikeOut
    match: Optional[MatchBriefOut] = None
    conversation: Optional[ConversationBriefOut] = None
    conversation_notice: Optional[str] = None


class DailyNoteQuotaOut(BaseModel):
    used_today: int
    daily_limit: int
    remaining_today: int
    resets_note: str
