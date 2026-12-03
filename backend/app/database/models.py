from datetime import date, datetime, timezone
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    auth_provider: Mapped[str] = mapped_column(String(32), nullable=False, default="local")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    age_verified_18_plus: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    max_chat_slots: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    daily_note_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=8)
    accepted_terms_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    accepted_privacy_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    profile: Mapped["Profile | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    photos: Mapped[list["ProfilePhoto"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", order_by="ProfilePhoto.display_order"
    )
    prompts: Mapped[list["ProfilePrompt"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", order_by="ProfilePrompt.display_order"
    )
    interests: Mapped[list["Interest"]] = relationship(
        secondary="user_interests", back_populates="users"
    )


class Profile(Base):
    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint("preferred_age_min >= 18", name="ck_profiles_age_min_adult"),
        CheckConstraint("preferred_age_max >= preferred_age_min", name="ck_profiles_age_range"),
        CheckConstraint("preferred_max_distance_km >= 1", name="ck_profiles_distance_pos"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    bio: Mapped[str] = mapped_column(Text, nullable=False, default="")
    gender: Mapped[str] = mapped_column(String(40), nullable=False)
    pronouns: Mapped[str | None] = mapped_column(String(32), nullable=True)
    interested_in: Mapped[str] = mapped_column(String(40), nullable=False, default="everyone")
    location: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    hometown: Mapped[str | None] = mapped_column(String(100), nullable=True)
    height_cm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    education_level: Mapped[str | None] = mapped_column(String(80), nullable=True)
    languages: Mapped[str | None] = mapped_column(String(160), nullable=True)
    drinking: Mapped[str | None] = mapped_column(String(32), nullable=True)
    smoking: Mapped[str | None] = mapped_column(String(32), nullable=True)
    exercise: Mapped[str | None] = mapped_column(String(32), nullable=True)
    pets: Mapped[str | None] = mapped_column(String(60), nullable=True)
    family_plans: Mapped[str | None] = mapped_column(String(60), nullable=True)
    approximate_latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    approximate_longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    location_sharing_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    relationship_intention: Mapped[str] = mapped_column(
        String(60), nullable=False, default="meaningful_dating"
    )
    occupation_or_college: Mapped[str | None] = mapped_column(String(120), nullable=True)
    preferred_age_min: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    preferred_age_max: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    preferred_max_distance_km: Mapped[int] = mapped_column(Integer, nullable=False, default=25)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    user: Mapped["User"] = relationship(back_populates="profile")


class ProfilePhoto(Base):
    __tablename__ = "profile_photos"
    __table_args__ = (
        CheckConstraint("display_order >= 0 AND display_order < 6", name="ck_photo_order_bounds"),
        Index("ix_profile_photos_user_order", "user_id", "display_order"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    caption: Mapped[str | None] = mapped_column(String(140), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    user: Mapped["User"] = relationship(back_populates="photos")


class Interest(Base):
    __tablename__ = "interests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="lifestyle")

    users: Mapped[list["User"]] = relationship(
        secondary="user_interests", back_populates="interests"
    )


class UserInterest(Base):
    __tablename__ = "user_interests"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    interest_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("interests.id", ondelete="CASCADE"), primary_key=True
    )


class ProfilePrompt(Base):
    __tablename__ = "profile_prompts"
    __table_args__ = (Index("ix_profile_prompts_user", "user_id", "display_order"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    question: Mapped[str] = mapped_column(String(200), nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    user: Mapped["User"] = relationship(back_populates="prompts")


class Like(Base):
    __tablename__ = "likes"
    __table_args__ = (
        CheckConstraint("sender_id <> receiver_id", name="ck_likes_no_self"),
        CheckConstraint("status IN ('pending', 'accepted', 'declined')", name="ck_likes_status"),
        CheckConstraint("target_type IN ('prompt', 'photo', 'profile')", name="ck_likes_target_type"),
        UniqueConstraint("sender_id", "receiver_id", name="uq_likes_sender_receiver"),
        Index("ix_likes_receiver_status", "receiver_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    sender_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    receiver_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    target_type: Mapped[str] = mapped_column(String(20), nullable=False, default="prompt")
    target_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    target_preview: Mapped[str | None] = mapped_column(String(220), nullable=True)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint("user1_id < user2_id", name="ck_matches_canonical_order"),
        CheckConstraint("status IN ('active', 'closed', 'unmatched')", name="ck_matches_status"),
        UniqueConstraint("user1_id", "user2_id", name="uq_matches_pair"),
        Index("ix_matches_users", "user1_id", "user2_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user1_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    user2_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    origin_like_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("likes.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'paused', 'closed')", name="ck_conversations_status"),
        Index("ix_conversations_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    match_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("matches.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    paused_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    close_requested_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    closed_reason: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("message_type IN ('text', 'date_plan_card', 'system')", name="ck_message_type"),
        Index("ix_messages_conversation_created", "conversation_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    conversation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False
    )
    sender_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    message_type: Mapped[str] = mapped_column(String(24), nullable=False, default="text")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DatePlan(Base):
    __tablename__ = "date_plans"
    __table_args__ = (
        CheckConstraint("budget > 0", name="ck_date_plans_budget_positive"),
        CheckConstraint(
            "status IN ('proposed', 'approved', 'revision_requested', 'superseded')",
            name="ck_date_plans_status",
        ),
        Index("ix_date_plans_conversation", "conversation_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    conversation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False
    )
    proposed_by: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    budget: Mapped[int] = mapped_column(Integer, nullable=False)
    preferred_date: Mapped[str] = mapped_column(String(80), nullable=False)
    preferences: Mapped[dict] = mapped_column(JSON, nullable=False)
    itinerary: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="proposed")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class DatePlanVote(Base):
    __tablename__ = "date_plan_votes"
    __table_args__ = (
        CheckConstraint("decision IN ('approved', 'request_changes')", name="ck_date_plan_vote_decision"),
        UniqueConstraint("date_plan_id", "user_id", name="uq_date_plan_votes_plan_user"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    date_plan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("date_plans.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    decision: Mapped[str] = mapped_column(String(24), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class ActivityPost(Base):
    __tablename__ = "activity_posts"
    __table_args__ = (
        CheckConstraint("max_participants >= 2 AND max_participants <= 50", name="ck_activity_max_part"),
        CheckConstraint("format_preference IN ('group', 'one_to_one')", name="ck_activity_format"),
        CheckConstraint("status IN ('open', 'full', 'cancelled', 'completed')", name="ck_activity_status"),
        Index("ix_activity_posts_type_loc", "activity_type", "location", "event_time"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    creator_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    activity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    max_participants: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    format_preference: Mapped[str] = mapped_column(String(20), nullable=False, default="group")
    visibility: Mapped[str] = mapped_column(String(30), nullable=False, default="public")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class ActivityParticipant(Base):
    __tablename__ = "activity_participants"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'accepted', 'rejected', 'left')", name="ck_act_part_status"),
        UniqueConstraint("activity_post_id", "user_id", name="uq_activity_participant"),
        Index("ix_activity_participants_post_status", "activity_post_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    activity_post_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("activity_posts.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    intro_note: Mapped[str | None] = mapped_column(String(240), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class Block(Base):
    __tablename__ = "blocks"
    __table_args__ = (
        CheckConstraint("blocker_id <> blocked_id", name="ck_blocks_no_self"),
        UniqueConstraint("blocker_id", "blocked_id", name="uq_blocks_pair"),
        Index("ix_blocks_blocker", "blocker_id"),
        Index("ix_blocks_blocked", "blocked_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    blocker_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    blocked_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint("reporter_id <> reported_user_id", name="ck_reports_no_self"),
        CheckConstraint("status IN ('open', 'under_review', 'resolved')", name="ck_reports_status"),
        CheckConstraint(
            "context_type IN ('profile', 'conversation', 'activity', 'general')",
            name="ck_reports_context",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    reporter_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    reported_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    context_type: Mapped[str] = mapped_column(String(24), nullable=False, default="general")
    context_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    reason: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class AIInterview(Base):
    __tablename__ = "ai_interviews"
    __table_args__ = (
        CheckConstraint("status IN ('in_progress', 'completed')", name="ck_ai_interview_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    transcript: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="in_progress")
    summary_narrative: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_traits: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    turn_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class WeeklyAIMatch(Base):
    __tablename__ = "weekly_ai_matches"
    __table_args__ = (
        CheckConstraint("user_id <> matched_user_id", name="ck_weekly_match_no_self"),
        CheckConstraint("status IN ('active', 'connected', 'dismissed')", name="ck_weekly_match_status"),
        Index("ix_weekly_ai_matches_user", "user_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    matched_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    compatibility_score: Mapped[float] = mapped_column(Float, nullable=False)
    frequency_headline: Mapped[str] = mapped_column(String(180), nullable=False)
    reasons: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")
    next_eligible_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
