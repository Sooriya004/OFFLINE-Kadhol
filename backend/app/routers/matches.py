from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.database.models import Conversation, Like, Match, User
from app.schemas.connect import MatchDetailOut
from app.services.matching_service import get_blocked_user_ids, serialize_public_profile

router = APIRouter(prefix="/matches", tags=["Matches"])


@router.get("", response_model=List[MatchDetailOut])
def list_matches(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    blocked_ids = get_blocked_user_ids(db, current_user.id)
    rows = db.execute(
        select(Match)
        .where(
            or_(Match.user1_id == current_user.id, Match.user2_id == current_user.id),
            Match.status == "active",
        )
        .order_by(Match.created_at.desc())
    ).scalars().all()

    results: List[MatchDetailOut] = []
    for match in rows:
        other_id = match.user2_id if match.user1_id == current_user.id else match.user1_id
        if other_id in blocked_ids:
            continue
        other_user = db.get(User, other_id)
        if not other_user or not other_user.is_active or not other_user.profile:
            continue

        conv = db.execute(
            select(Conversation).where(Conversation.match_id == match.id)
        ).scalar_one_or_none()
        origin_comment = None
        origin_preview = None
        if match.origin_like_id:
            like = db.get(Like, match.origin_like_id)
            if like:
                origin_comment = like.comment
                origin_preview = like.target_preview

        results.append(
            MatchDetailOut(
                id=match.id,
                status=match.status,
                created_at=match.created_at,
                other_user=serialize_public_profile(db, other_user, viewer_profile=current_user.profile),
                origin_comment=origin_comment,
                origin_target_preview=origin_preview,
                conversation_id=conv.id if conv else None,
                conversation_status=conv.status if conv else None,
            )
        )
    return results
