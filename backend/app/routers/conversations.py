from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.database.models import Match, User
from app.schemas.connect import (
    ConversationOut,
    ConversationsListResponse,
    ConversationStartRequest,
    SlotStatusOut,
)
from app.services.conversation_service import (
    _build_conversation_out,
    activate_conversation_for_match,
    get_authorized_conversation,
    get_slot_status,
    list_user_conversations_and_matches,
    pause_conversation,
    request_or_confirm_mutual_close,
    resume_conversation,
)
from app.services.realtime_service import ws_manager

router = APIRouter(prefix="/conversations", tags=["Connect & Conversations"])


@router.get("", response_model=ConversationsListResponse)
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_user_conversations_and_matches(db, current_user)


@router.get("/slots", response_model=SlotStatusOut)
def get_my_slots(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_slot_status(db, current_user.id)


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def start_conversation(
    payload: ConversationStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = db.get(Match, payload.match_id)
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found.")
    conv = activate_conversation_for_match(db, match, current_user.id)
    built = _build_conversation_out(db, conv, match, current_user)
    if not built:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Participant profile missing.")
    return built


@router.get("/{conversation_id}", response_model=ConversationOut)
def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv, match, _ = get_authorized_conversation(db, conversation_id, current_user.id)
    built = _build_conversation_out(db, conv, match, current_user)
    if not built:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Participant profile missing.")
    return built


@router.post("/{conversation_id}/pause", response_model=ConversationOut)
async def pause_conv(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = pause_conversation(db, conversation_id, current_user)
    await ws_manager.broadcast(conversation_id, {"type": "conversation_updated", "status": result.status})
    return result


@router.post("/{conversation_id}/resume", response_model=ConversationOut)
async def resume_conv(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = resume_conversation(db, conversation_id, current_user)
    await ws_manager.broadcast(conversation_id, {"type": "conversation_updated", "status": result.status})
    return result


@router.post("/{conversation_id}/close", response_model=ConversationOut)
async def close_conv(
    conversation_id: str,
    force_unmatch: bool = Body(default=False, embed=True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = request_or_confirm_mutual_close(db, conversation_id, current_user, force_unmatch=force_unmatch)
    await ws_manager.broadcast(
        conversation_id,
        {
            "type": "conversation_updated",
            "status": result.status,
            "close_requested_by": result.close_requested_by,
        },
    )
    return result
