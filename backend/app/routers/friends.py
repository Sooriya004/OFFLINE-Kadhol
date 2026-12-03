from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.security import calculate_age
from app.database.connection import get_db
from app.database.models import ActivityParticipant, ActivityPost, User
from app.schemas.friends import (
    ActivityCreatorOut,
    ActivityDecisionRequest,
    ActivityJoinRequest,
    ActivityParticipantOut,
    ActivityPostCreate,
    ActivityPostOut,
)
from app.services.matching_service import get_blocked_user_ids

router = APIRouter(prefix="/friends", tags=["Friends & Activities"])


def _serialize_activity(db: Session, post: ActivityPost, current_user: User) -> ActivityPostOut:
    creator = db.get(User, post.creator_id)
    if not creator or not creator.profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity host not found.")

    creator_avatar = creator.photos[0].storage_path if creator.photos else None
    creator_out = ActivityCreatorOut(
        user_id=creator.id,
        display_name=creator.profile.display_name,
        age=calculate_age(creator.profile.date_of_birth),
        location=creator.profile.location,
        occupation_or_college=creator.profile.occupation_or_college,
        avatar_url=creator_avatar,
    )

    all_parts = db.execute(
        select(ActivityParticipant)
        .where(ActivityParticipant.activity_post_id == post.id)
        .order_by(ActivityParticipant.created_at.asc())
    ).scalars().all()

    accepted_count = 1  # host occupies 1 spot
    my_status: Optional[str] = "creator" if current_user.id == post.creator_id else None
    visible_parts: List[ActivityParticipantOut] = []

    for part in all_parts:
        if part.user_id == current_user.id:
            my_status = part.status
        if part.status == "accepted":
            accepted_count += 1

        # Creators see pending + accepted requests; regular viewers see accepted participants + their own request
        is_visible = (
            part.status == "accepted"
            or current_user.id == post.creator_id
            or part.user_id == current_user.id
        )
        if not is_visible:
            continue

        u = db.get(User, part.user_id)
        if not u or not u.profile:
            continue
        visible_parts.append(
            ActivityParticipantOut(
                id=part.id,
                user_id=u.id,
                display_name=u.profile.display_name,
                location=u.profile.location,
                avatar_url=u.photos[0].storage_path if u.photos else None,
                status=part.status,
                intro_note=part.intro_note,
                created_at=part.created_at,
            )
        )

    return ActivityPostOut(
        id=post.id,
        creator=creator_out,
        title=post.title,
        description=post.description,
        activity_type=post.activity_type,
        location=post.location,
        event_time=post.event_time,
        max_participants=post.max_participants,
        current_participants_count=accepted_count,
        format_preference=post.format_preference,
        visibility=post.visibility,
        status=post.status,
        my_participation_status=my_status,
        participants=visible_parts,
        created_at=post.created_at,
    )


@router.get("/activities", response_model=List[ActivityPostOut])
def list_activities(
    location: Optional[str] = Query(default=None),
    activity_type: Optional[str] = Query(default=None),
    format_preference: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    blocked_ids = get_blocked_user_ids(db, current_user.id)
    posts = db.execute(
        select(ActivityPost)
        .where(ActivityPost.status.in_(["open", "full"]))
        .order_by(ActivityPost.event_time.asc())
    ).scalars().all()

    results: List[ActivityPostOut] = []
    for post in posts:
        if post.creator_id in blocked_ids:
            continue
        if location and location.strip().lower() not in post.location.lower():
            continue
        if activity_type and activity_type != "all" and post.activity_type != activity_type:
            continue
        if format_preference and format_preference != "all" and post.format_preference != format_preference:
            continue
        if q:
            ql = q.strip().lower()
            if ql not in post.title.lower() and ql not in post.description.lower() and ql not in post.location.lower():
                continue
        results.append(_serialize_activity(db, post, current_user))
    return results


@router.post("/activities", response_model=ActivityPostOut, status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: ActivityPostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    max_p = 2 if payload.format_preference == "one_to_one" else payload.max_participants
    post = ActivityPost(
        creator_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        activity_type=payload.activity_type.strip().lower(),
        location=payload.location.strip(),
        event_time=payload.event_time,
        max_participants=max_p,
        format_preference=payload.format_preference,
        visibility=payload.visibility,
        status="open",
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return _serialize_activity(db, post, current_user)


@router.get("/activities/{post_id}", response_model=ActivityPostOut)
def get_activity_detail(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.get(ActivityPost, post_id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity post not found.")
    if post.creator_id in get_blocked_user_ids(db, current_user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity unavailable.")
    return _serialize_activity(db, post, current_user)


@router.post("/activities/{post_id}/join", response_model=ActivityPostOut)
def request_to_join_activity(
    post_id: str,
    payload: ActivityJoinRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.get(ActivityPost, post_id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity post not found.")
    if post.creator_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You are already the host of this activity.")
    if post.creator_id in get_blocked_user_ids(db, current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot join this activity.")
    if post.status != "open":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Activity is currently {post.status}.")

    existing = db.execute(
        select(ActivityParticipant).where(
            ActivityParticipant.activity_post_id == post.id,
            ActivityParticipant.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if existing:
        if existing.status in ("pending", "accepted"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"You have already submitted a request (status: {existing.status}).",
            )
        existing.status = "pending"
        existing.intro_note = payload.intro_note.strip() if payload.intro_note else None
        existing.updated_at = datetime.now(timezone.utc)
    else:
        db.add(
            ActivityParticipant(
                activity_post_id=post.id,
                user_id=current_user.id,
                status="pending",
                intro_note=payload.intro_note.strip() if payload.intro_note else None,
            )
        )

    db.commit()
    db.refresh(post)
    return _serialize_activity(db, post, current_user)


@router.post("/activities/{post_id}/participants/{participant_id}/decide", response_model=ActivityPostOut)
def decide_participant(
    post_id: str,
    participant_id: str,
    payload: ActivityDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.get(ActivityPost, post_id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity post not found.")
    if post.creator_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the activity creator can approve requests.")

    participant = db.get(ActivityParticipant, participant_id)
    if not participant or participant.activity_post_id != post.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Participation request not found.")

    accepted_now = db.execute(
        select(ActivityParticipant).where(
            ActivityParticipant.activity_post_id == post.id,
            ActivityParticipant.status == "accepted",
        )
    ).scalars().all()
    total_with_host = 1 + len(accepted_now)

    if payload.decision == "accepted" and participant.status != "accepted":
        if total_with_host >= post.max_participants:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This activity has reached max capacity.")
        participant.status = "accepted"
        if total_with_host + 1 >= post.max_participants:
            post.status = "full"
    elif payload.decision == "rejected":
        participant.status = "rejected"
        if post.status == "full":
            post.status = "open"

    participant.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(post)
    return _serialize_activity(db, post, current_user)


@router.post("/activities/{post_id}/leave", response_model=ActivityPostOut)
def leave_activity(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.get(ActivityPost, post_id)
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity post not found.")
    if post.creator_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Creators can cancel the activity instead of leaving.")

    participant = db.execute(
        select(ActivityParticipant).where(
            ActivityParticipant.activity_post_id == post.id,
            ActivityParticipant.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if not participant or participant.status not in ("pending", "accepted"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active participation not found.")

    participant.status = "left"
    participant.updated_at = datetime.now(timezone.utc)
    if post.status == "full":
        post.status = "open"

    db.commit()
    db.refresh(post)
    return _serialize_activity(db, post, current_user)


@router.delete("/activities/{post_id}", status_code=status.HTTP_200_OK)
def cancel_activity(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    post = db.get(ActivityPost, post_id)
    if not post or post.creator_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found or unauthorized.")
    post.status = "cancelled"
    db.commit()
    return {"message": "Activity cancelled."}
