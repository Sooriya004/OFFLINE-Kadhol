from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.rate_limit import limit_requests
from app.database.connection import get_db
from app.database.models import Block, Conversation, Match, Message, Report, User
from app.schemas.safety import BlockCreateRequest, BlockedUserOut, ReportCreateRequest, ReportOut

router = APIRouter(prefix="/safety", tags=["Safety, Blocking & Reporting"])


@router.get("/blocks", response_model=List[BlockedUserOut])
def list_blocked_users(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Block).where(Block.blocker_id == current_user.id).order_by(Block.created_at.desc())
    ).scalars().all()
    results: List[BlockedUserOut] = []
    for row in rows:
        target = db.get(User, row.blocked_id)
        if not target or not target.profile:
            continue
        results.append(
            BlockedUserOut(
                user_id=target.id,
                display_name=target.profile.display_name,
                location=target.profile.location,
                blocked_at=row.created_at,
            )
        )
    return results


@router.post("/blocks", response_model=BlockedUserOut, status_code=status.HTTP_201_CREATED)
def block_user(
    payload: BlockCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.blocked_user_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot block yourself.")

    target = db.get(User, payload.blocked_user_id)
    if not target or not target.profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found.")

    existing = db.execute(
        select(Block).where(
            Block.blocker_id == current_user.id,
            Block.blocked_id == payload.blocked_user_id,
        )
    ).scalar_one_or_none()

    if not existing:
        existing = Block(blocker_id=current_user.id, blocked_id=payload.blocked_user_id)
        db.add(existing)

    # Immediately close any shared active/paused match & conversation so slots are freed safely
    u1, u2 = sorted([current_user.id, payload.blocked_user_id])
    match = db.execute(select(Match).where(Match.user1_id == u1, Match.user2_id == u2)).scalar_one_or_none()
    if match:
        match.status = "unmatched"
        conv = db.execute(select(Conversation).where(Conversation.match_id == match.id)).scalar_one_or_none()
        if conv and conv.status in ("active", "paused"):
            now = datetime.now(timezone.utc)
            conv.status = "closed"
            conv.closed_reason = "blocked"
            conv.closed_at = now
            conv.updated_at = now
            db.add(
                Message(
                    conversation_id=conv.id,
                    sender_id=current_user.id,
                    content="This conversation was closed for safety reasons.",
                    message_type="system",
                )
            )

    db.commit()
    db.refresh(existing)
    return BlockedUserOut(
        user_id=target.id,
        display_name=target.profile.display_name,
        location=target.profile.location,
        blocked_at=existing.created_at,
    )


@router.delete("/blocks/{user_id}", status_code=status.HTTP_200_OK)
def unblock_user(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    block = db.execute(
        select(Block).where(and_(Block.blocker_id == current_user.id, Block.blocked_id == user_id))
    ).scalar_one_or_none()
    if not block:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block record not found.")
    db.delete(block)
    db.commit()
    return {"message": "User unblocked."}


@router.get("/reports", response_model=List[ReportOut])
def list_my_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Report).where(Report.reporter_id == current_user.id).order_by(Report.created_at.desc())
    ).scalars().all()
    return [
        ReportOut(
            id=r.id,
            reported_user_id=r.reported_user_id,
            context_type=r.context_type,
            reason=r.reason,
            status=r.status,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post(
    "/reports",
    response_model=ReportOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_requests("create_report", max_requests=20, window_seconds=60))],
)
def create_report(
    payload: ReportCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.reported_user_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot report yourself.")

    target = db.get(User, payload.reported_user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reported user not found.")

    report = Report(
        reporter_id=current_user.id,
        reported_user_id=payload.reported_user_id,
        context_type=payload.context_type,
        context_id=payload.context_id,
        reason=payload.reason.strip(),
        description=payload.description.strip(),
        status="open",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return ReportOut(
        id=report.id,
        reported_user_id=report.reported_user_id,
        context_type=report.context_type,
        reason=report.reason,
        status=report.status,
        created_at=report.created_at,
    )
