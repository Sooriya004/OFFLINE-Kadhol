from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

from app.schemas.profile import ProfilePublicOut


class SlotStatusOut(BaseModel):
    occupied_slots: int
    max_slots: int = 3
    active_count: int
    paused_count: int
    remaining_slots: int
    is_full: bool
    explanation: str


class MatchDetailOut(BaseModel):
    id: str
    status: str
    created_at: datetime
    other_user: ProfilePublicOut
    origin_comment: Optional[str] = None
    origin_target_preview: Optional[str] = None
    conversation_id: Optional[str] = None
    conversation_status: Optional[str] = None


class ConversationStartRequest(BaseModel):
    match_id: str


class MessageOut(BaseModel):
    id: str
    conversation_id: str
    sender_id: str
    content: str
    message_type: str
    created_at: datetime
    read_at: Optional[datetime] = None


class ConversationOut(BaseModel):
    id: str
    match_id: str
    status: str
    paused_by: Optional[str] = None
    close_requested_by: Optional[str] = None
    closed_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    closed_at: Optional[datetime] = None
    other_user: ProfilePublicOut
    last_message: Optional[MessageOut] = None
    unread_count: int = 0
    origin_comment: Optional[str] = None
    both_location_consented: bool = False


class ConversationsListResponse(BaseModel):
    slot_status: SlotStatusOut
    conversations: List[ConversationOut]
    ready_matches: List[MatchDetailOut]


class MessageCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def clean_content(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Message cannot be empty.")
        return stripped
