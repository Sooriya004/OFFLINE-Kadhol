from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.core.rate_limit import limit_requests
from app.database.connection import get_db
from app.database.models import Conversation, DatePlan, DatePlanVote, Match, Message, User
from app.schemas.date_planner import (
    DateItinerary,
    DatePlanOut,
    DatePlanRequest,
    DatePlanVoteOut,
    DatePlanVoteRequest,
)
from app.services.conversation_service import get_authorized_conversation
from app.services.itinerary_service import generate_date_itinerary
from app.services.realtime_service import ws_manager

router = APIRouter(tags=["AI Date Planner"])


@router.get("/date-plans/status")
def get_planner_status():
    settings = get_settings()
    return {
        "gemini_configured": bool(settings.GEMINI_API_KEY.strip()),
        "gemini_model": settings.GEMINI_MODEL,
        "places_provider": settings.active_places_provider,
    }


def _serialize_date_plan(db: Session, plan: DatePlan) -> DatePlanOut:
    votes_rows = db.execute(
        select(DatePlanVote).where(DatePlanVote.date_plan_id == plan.id)
    ).scalars().all()
    votes_out: List[DatePlanVoteOut] = []
    for v in votes_rows:
        voter = db.get(User, v.user_id)
        name = voter.profile.display_name if voter and voter.profile else "Member"
        votes_out.append(
            DatePlanVoteOut(
                user_id=v.user_id,
                display_name=name,
                decision=v.decision,
                note=v.note,
                updated_at=v.updated_at,
            )
        )

    return DatePlanOut(
        id=plan.id,
        conversation_id=plan.conversation_id,
        proposed_by=plan.proposed_by,
        budget=plan.budget,
        preferred_date=plan.preferred_date,
        preferences=plan.preferences,
        itinerary=DateItinerary.model_validate(plan.itinerary),
        status=plan.status,
        version=plan.version,
        votes=votes_out,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


@router.get("/date-plans", response_model=List[DatePlanOut])
def list_all_my_date_plans(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(DatePlan)
        .join(Conversation, Conversation.id == DatePlan.conversation_id)
        .join(Match, Match.id == Conversation.match_id)
        .where(or_(Match.user1_id == current_user.id, Match.user2_id == current_user.id))
        .order_by(DatePlan.updated_at.desc())
    ).scalars().all()
    return [_serialize_date_plan(db, row) for row in rows]


@router.get("/conversations/{conversation_id}/date-plans", response_model=List[DatePlanOut])
def list_conversation_date_plans(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_authorized_conversation(db, conversation_id, current_user.id)
    rows = db.execute(
        select(DatePlan)
        .where(DatePlan.conversation_id == conversation_id)
        .order_by(DatePlan.version.desc(), DatePlan.created_at.desc())
    ).scalars().all()
    return [_serialize_date_plan(db, row) for row in rows]


@router.post(
    "/date-plans/generate",
    response_model=DatePlanOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_requests("date_plan_generate", max_requests=15, window_seconds=60))],
)
async def generate_date_plan(
    payload: DatePlanRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv, _, other_user_id = get_authorized_conversation(db, payload.conversation_id, current_user.id)
    if conv.status == "closed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot plan a date inside a closed conversation.",
        )

    other_user = db.get(User, other_user_id)
    recent_msgs = db.execute(
        select(Message)
        .where(Message.conversation_id == conv.id, Message.message_type == "text")
        .order_by(Message.created_at.desc())
        .limit(6)
    ).scalars().all()

    def _profile_brief(u: Optional[User]) -> dict:
        if not u or not u.profile:
            return {}
        return {
            "name": u.profile.display_name,
            "neighborhood": u.profile.location,
            "interests": [i.name for i in u.interests],
            "prompts": [{"q": p.question, "a": p.answer} for p in u.prompts[:2]],
        }

    conversation_context = {
        "person_a": _profile_brief(current_user),
        "person_b": _profile_brief(other_user),
        "recent_chat_snippets": [m.content[:140] for m in reversed(recent_msgs)],
    }

    itinerary = await generate_date_itinerary(
        payload,
        conversation_context=conversation_context,
    )

    prior_plans = db.execute(
        select(DatePlan).where(DatePlan.conversation_id == conv.id)
    ).scalars().all()
    next_version = max((p.version for p in prior_plans), default=0) + 1
    for prior in prior_plans:
        if prior.status in ("proposed", "revision_requested"):
            prior.status = "superseded"

    plan = DatePlan(
        conversation_id=conv.id,
        proposed_by=current_user.id,
        budget=payload.budget_inr,
        preferred_date=payload.preferred_date,
        preferences=payload.model_dump(exclude={"conversation_id"}),
        itinerary=itinerary.model_dump(mode="json"),
        status="proposed",
        version=next_version,
    )
    db.add(plan)
    db.flush()

    # Proposer automatically approves their generated plan
    db.add(
        DatePlanVote(
            date_plan_id=plan.id,
            user_id=current_user.id,
            decision="approved",
            note="Proposed this itinerary",
        )
    )

    proposer_name = current_user.profile.display_name if current_user.profile else "Your match"
    card_msg = Message(
        conversation_id=conv.id,
        sender_id=current_user.id,
        content=(
            f"{proposer_name} proposed a date plan (v{next_version}): "
            f"{itinerary.title} in {itinerary.meeting_area} (Est. ₹{itinerary.total_estimated_cost_inr} for two)."
        ),
        message_type="date_plan_card",
    )
    conv.updated_at = datetime.now(timezone.utc)
    db.add(card_msg)
    db.commit()
    db.refresh(plan)

    out = _serialize_date_plan(db, plan)
    await ws_manager.broadcast(
        conv.id,
        {"type": "date_plan_updated", "date_plan": out.model_dump(mode="json")},
    )
    return out


@router.post("/date-plans/{plan_id}/vote", response_model=DatePlanOut)
async def vote_on_date_plan(
    plan_id: str,
    payload: DatePlanVoteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = db.get(DatePlan, plan_id)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Date plan not found.")

    conv, match, _ = get_authorized_conversation(db, plan.conversation_id, current_user.id)

    vote = db.execute(
        select(DatePlanVote).where(
            DatePlanVote.date_plan_id == plan.id,
            DatePlanVote.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if vote:
        vote.decision = payload.decision
        vote.note = payload.note
        vote.updated_at = datetime.now(timezone.utc)
    else:
        vote = DatePlanVote(
            date_plan_id=plan.id,
            user_id=current_user.id,
            decision=payload.decision,
            note=payload.note,
        )
        db.add(vote)

    db.flush()

    all_votes = db.execute(
        select(DatePlanVote).where(DatePlanVote.date_plan_id == plan.id)
    ).scalars().all()
    vote_by_user = {v.user_id: v.decision for v in all_votes}

    previous_status = plan.status
    if any(d == "request_changes" for d in vote_by_user.values()):
        plan.status = "revision_requested"
    elif (
        vote_by_user.get(match.user1_id) == "approved"
        and vote_by_user.get(match.user2_id) == "approved"
    ):
        plan.status = "approved"
        if previous_status != "approved":
            db.add(
                Message(
                    conversation_id=conv.id,
                    sender_id=current_user.id,
                    content=f"Date itinerary v{plan.version} is mutually approved! See you offline.",
                    message_type="system",
                )
            )
    else:
        plan.status = "proposed"

    plan.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(plan)

    out = _serialize_date_plan(db, plan)
    await ws_manager.broadcast(
        conv.id,
        {"type": "date_plan_updated", "date_plan": out.model_dump(mode="json")},
    )
    return out
