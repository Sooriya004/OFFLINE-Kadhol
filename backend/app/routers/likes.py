from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.rate_limit import limit_requests
from app.database.connection import get_db
from app.database.models import Like, User
from app.schemas.discovery import (
    DailyNoteQuotaOut,
    IncomingLikeOut,
    LikeCreateRequest,
    LikeOut,
    LikeRespondRequest,
    LikeRespondResponse,
)
from app.services.matching_service import (
    get_daily_note_quota,
    list_incoming_likes,
    respond_to_incoming_like,
    send_contextual_like,
)

router = APIRouter(prefix="/likes", tags=["Likes & Interests"])


@router.get("/quota", response_model=DailyNoteQuotaOut)
def get_note_quota(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_daily_note_quota(db, current_user)


@router.post(
    "",
    response_model=LikeOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_requests("send_like", max_requests=30, window_seconds=60))],
)
def create_like(
    payload: LikeCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return send_contextual_like(db, current_user, payload)


@router.get("/incoming", response_model=List[IncomingLikeOut])
def get_incoming_likes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_incoming_likes(db, current_user)


@router.get("/sent", response_model=List[LikeOut])
def get_sent_likes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Like).where(Like.sender_id == current_user.id).order_by(Like.created_at.desc())
    ).scalars().all()
    return [
        LikeOut(
            id=r.id,
            sender_id=r.sender_id,
            receiver_id=r.receiver_id,
            target_type=r.target_type,
            target_id=r.target_id,
            target_preview=r.target_preview,
            comment=r.comment,
            status=r.status,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/{like_id}/respond", response_model=LikeRespondResponse)
def respond_like(
    like_id: str,
    payload: LikeRespondRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return respond_to_incoming_like(
        db,
        receiver=current_user,
        like_id=like_id,
        decision=payload.decision,
        start_conversation=payload.start_conversation,
    )
