from datetime import datetime, timezone
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.connection import transactional_user_pair_lock
from app.database.models import Conversation, Like, Match, Message, User
from app.schemas.connect import (
    ConversationOut,
    ConversationsListResponse,
    MatchDetailOut,
    MessageOut,
    SlotStatusOut,
)
from app.services.matching_service import get_blocked_user_ids, serialize_public_profile

MAX_OCCUPIED_CONVERSATIONS = 3


def get_user_max_slots(db: Session, user_id: str) -> int:
    user = db.get(User, user_id)
    if user and user.max_chat_slots and user.max_chat_slots > 0:
        return int(user.max_chat_slots)
    return get_settings().MAX_CHAT_SLOTS_DEFAULT or MAX_OCCUPIED_CONVERSATIONS


def count_occupied_slots(db: Session, user_id: str) -> Tuple[int, int]:
    """Return (active_count, paused_count). Both active and paused conversations occupy a slot."""
    rows = db.execute(
        select(Conversation.status, func.count(Conversation.id))
        .join(Match, Match.id == Conversation.match_id)
        .where(
            or_(Match.user1_id == user_id, Match.user2_id == user_id),
            Conversation.status.in_(["active", "paused"]),
        )
        .group_by(Conversation.status)
    ).all()

    counts = {row[0]: int(row[1]) for row in rows}
    return counts.get("active", 0), counts.get("paused", 0)


def get_slot_status(db: Session, user_id: str) -> SlotStatusOut:
    max_slots = get_user_max_slots(db, user_id)
    active_count, paused_count = count_occupied_slots(db, user_id)
    occupied = active_count + paused_count
    remaining = max(0, max_slots - occupied)
    is_full = occupied >= max_slots

    if is_full:
        explanation = (
            f"You are already talking to {max_slots} people at this moment "
            f"({active_count} active, {paused_count} paused). Close a conversation to open room for a new match."
        )
    else:
        explanation = (
            f"{occupied} of {max_slots} conversation slots used "
            f"({active_count} active, {paused_count} paused). {remaining} slot(s) available."
        )

    return SlotStatusOut(
        occupied_slots=occupied,
        max_slots=max_slots,
        active_count=active_count,
        paused_count=paused_count,
        remaining_slots=remaining,
        is_full=is_full,
        explanation=explanation,
    )


def activate_conversation_for_match(db: Session, match: Match, actor_user_id: str) -> Conversation:
    """
    Transactionally enforce OFFLINE's 3-conversation maximum for BOTH participants.
    Concurrent requests trying to activate a 4th conversation are serialized at the DB
    transaction boundary and rejected with HTTP 409 Conflict.
    """
    if actor_user_id not in (match.user1_id, match.user2_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not a participant in this match.")
    if match.status != "active":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot activate a conversation for an inactive or unmatched connection.",
        )

    other_user_id = match.user2_id if match.user1_id == actor_user_id else match.user1_id

    blocked = get_blocked_user_ids(db, actor_user_id)
    if other_user_id in blocked:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot open chat with blocked user.")

    with transactional_user_pair_lock(db, [match.user1_id, match.user2_id]):
        existing = db.execute(
            select(Conversation).where(Conversation.match_id == match.id)
        ).scalar_one_or_none()
        if existing:
            if existing.status in ("active", "paused"):
                return existing
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This conversation was closed and cannot be reopened.",
            )

        actor_max_slots = get_user_max_slots(db, actor_user_id)
        actor_active, actor_paused = count_occupied_slots(db, actor_user_id)
        actor_total = actor_active + actor_paused
        if actor_total >= actor_max_slots:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"You are already talking to {actor_max_slots} people at this moment "
                    f"({actor_active} active, {actor_paused} paused). Close an existing conversation to start this one."
                ),
            )

        other_max_slots = get_user_max_slots(db, other_user_id)
        other_active, other_paused = count_occupied_slots(db, other_user_id)
        other_total = other_active + other_paused
        if other_total >= other_max_slots:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Your match currently has all {other_max_slots} of their conversation slots occupied. "
                    "You can start chatting as soon as one of their slots opens."
                ),
            )

        conv = Conversation(match_id=match.id, status="active")
        db.add(conv)
        db.flush()

        # Anchor conversation with the original contextual comment if present
        if match.origin_like_id:
            origin_like = db.get(Like, match.origin_like_id)
            if origin_like:
                prompt_ctx = f' on "{origin_like.target_preview}"' if origin_like.target_preview else ""
                intro_text = (
                    f"Connected{prompt_ctx}: \"{origin_like.comment}\" — "
                    "Keep things intentional and consider planning an offline meeting when ready."
                )
                db.add(
                    Message(
                        conversation_id=conv.id,
                        sender_id=origin_like.sender_id,
                        content=intro_text,
                        message_type="system",
                    )
                )

        db.commit()
        db.refresh(conv)
        return conv


def get_authorized_conversation(db: Session, conversation_id: str, user_id: str) -> Tuple[Conversation, Match, str]:
    conv = db.get(Conversation, conversation_id)
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    match = db.get(Match, conv.match_id)
    if not match or user_id not in (match.user1_id, match.user2_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this conversation.",
        )
    other_user_id = match.user2_id if match.user1_id == user_id else match.user1_id
    return conv, match, other_user_id


def _build_conversation_out(
    db: Session, conv: Conversation, match: Match, current_user: User
) -> Optional[ConversationOut]:
    other_id = match.user2_id if match.user1_id == current_user.id else match.user1_id
    other_user = db.get(User, other_id)
    if not other_user or not other_user.profile:
        return None

    last_msg = db.execute(
        select(Message)
        .where(Message.conversation_id == conv.id)
        .order_by(Message.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    unread_count = db.execute(
        select(func.count(Message.id)).where(
            Message.conversation_id == conv.id,
            Message.sender_id != current_user.id,
            Message.read_at.is_(None),
        )
    ).scalar_one()

    origin_comment = None
    if match.origin_like_id:
        origin_like = db.get(Like, match.origin_like_id)
        if origin_like:
            origin_comment = origin_like.comment

    both_consented = bool(
        current_user.profile
        and current_user.profile.location_sharing_consent
        and other_user.profile.location_sharing_consent
    )

    return ConversationOut(
        id=conv.id,
        match_id=conv.match_id,
        status=conv.status,
        paused_by=conv.paused_by,
        close_requested_by=conv.close_requested_by,
        closed_reason=conv.closed_reason,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        closed_at=conv.closed_at,
        other_user=serialize_public_profile(db, other_user, viewer_profile=current_user.profile),
        last_message=(
            MessageOut(
                id=last_msg.id,
                conversation_id=last_msg.conversation_id,
                sender_id=last_msg.sender_id,
                content=last_msg.content,
                message_type=last_msg.message_type,
                created_at=last_msg.created_at,
                read_at=last_msg.read_at,
            )
            if last_msg
            else None
        ),
        unread_count=int(unread_count or 0),
        origin_comment=origin_comment,
        both_location_consented=both_consented,
    )


def list_user_conversations_and_matches(db: Session, current_user: User) -> ConversationsListResponse:
    slot_status = get_slot_status(db, current_user.id)
    blocked_ids = get_blocked_user_ids(db, current_user.id)

    matches = db.execute(
        select(Match)
        .where(
            or_(Match.user1_id == current_user.id, Match.user2_id == current_user.id),
            Match.status == "active",
        )
        .order_by(Match.created_at.desc())
    ).scalars().all()

    conversations: List[ConversationOut] = []
    ready_matches: List[MatchDetailOut] = []

    for match in matches:
        other_id = match.user2_id if match.user1_id == current_user.id else match.user1_id
        if other_id in blocked_ids:
            continue
        other_user = db.get(User, other_id)
        if not other_user or not other_user.is_active or not other_user.profile:
            continue

        conv = db.execute(select(Conversation).where(Conversation.match_id == match.id)).scalar_one_or_none()
        if conv:
            built = _build_conversation_out(db, conv, match, current_user)
            if built:
                conversations.append(built)
        else:
            origin_comment = None
            origin_preview = None
            if match.origin_like_id:
                like = db.get(Like, match.origin_like_id)
                if like:
                    origin_comment = like.comment
                    origin_preview = like.target_preview
            ready_matches.append(
                MatchDetailOut(
                    id=match.id,
                    status=match.status,
                    created_at=match.created_at,
                    other_user=serialize_public_profile(db, other_user, viewer_profile=current_user.profile),
                    origin_comment=origin_comment,
                    origin_target_preview=origin_preview,
                )
            )

    conversations.sort(key=lambda c: c.updated_at, reverse=True)
    return ConversationsListResponse(
        slot_status=slot_status,
        conversations=conversations,
        ready_matches=ready_matches,
    )


def pause_conversation(db: Session, conversation_id: str, user: User) -> ConversationOut:
    conv, match, _ = get_authorized_conversation(db, conversation_id, user.id)
    if conv.status == "closed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Closed conversations cannot be paused.")
    if conv.status == "paused":
        out = _build_conversation_out(db, conv, match, user)
        assert out is not None
        return out

    conv.status = "paused"
    conv.paused_by = user.id
    conv.updated_at = datetime.now(timezone.utc)
    db.add(
        Message(
            conversation_id=conv.id,
            sender_id=user.id,
            content=f"{user.profile.display_name if user.profile else 'Member'} paused this conversation. It continues to occupy a slot until closed.",
            message_type="system",
        )
    )
    db.commit()
    db.refresh(conv)
    out = _build_conversation_out(db, conv, match, user)
    assert out is not None
    return out


def resume_conversation(db: Session, conversation_id: str, user: User) -> ConversationOut:
    conv, match, _ = get_authorized_conversation(db, conversation_id, user.id)
    if conv.status == "closed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Closed conversations cannot be resumed.")
    if conv.status == "active":
        out = _build_conversation_out(db, conv, match, user)
        assert out is not None
        return out

    conv.status = "active"
    conv.paused_by = None
    conv.updated_at = datetime.now(timezone.utc)
    db.add(
        Message(
            conversation_id=conv.id,
            sender_id=user.id,
            content=f"{user.profile.display_name if user.profile else 'Member'} resumed this conversation.",
            message_type="system",
        )
    )
    db.commit()
    db.refresh(conv)
    out = _build_conversation_out(db, conv, match, user)
    assert out is not None
    return out


def request_or_confirm_mutual_close(
    db: Session, conversation_id: str, user: User, force_unmatch: bool = False
) -> ConversationOut:
    conv, match, _ = get_authorized_conversation(db, conversation_id, user.id)
    if conv.status == "closed":
        out = _build_conversation_out(db, conv, match, user)
        assert out is not None
        return out

    now = datetime.now(timezone.utc)
    name = user.profile.display_name if user.profile else "Member"

    if force_unmatch:
        conv.status = "closed"
        conv.closed_reason = "unmatched"
        conv.closed_at = now
        conv.updated_at = now
        match.status = "unmatched"
        db.add(
            Message(
                conversation_id=conv.id,
                sender_id=user.id,
                content=f"{name} ended this match and released the conversation slot.",
                message_type="system",
            )
        )
    elif conv.close_requested_by and conv.close_requested_by != user.id:
        # Second participant confirms -> mutual closure!
        conv.status = "closed"
        conv.closed_reason = "mutual"
        conv.closed_at = now
        conv.updated_at = now
        match.status = "closed"
        db.add(
            Message(
                conversation_id=conv.id,
                sender_id=user.id,
                content="Both participants mutually closed this conversation. Your conversation slot has been released.",
                message_type="system",
            )
        )
    else:
        conv.close_requested_by = user.id
        conv.updated_at = now
        db.add(
            Message(
                conversation_id=conv.id,
                sender_id=user.id,
                content=f"{name} proposed wrapping up this conversation mutually. Confirm to close and release both slots.",
                message_type="system",
            )
        )

    db.commit()
    db.refresh(conv)
    out = _build_conversation_out(db, conv, match, user)
    assert out is not None
    return out
