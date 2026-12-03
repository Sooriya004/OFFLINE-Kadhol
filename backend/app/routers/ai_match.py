from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.rate_limit import limit_requests
from app.database.connection import get_db
from app.database.models import User
from app.schemas.ai_match import (
    AIMatchDashboardOut,
    AIInterviewOut,
    InterviewReplyRequest,
    WeeklyAIMatchOut,
)
from app.services.ai_match_service import (
    complete_interview,
    generate_weekly_ai_match,
    get_ai_match_dashboard,
    reply_to_interview,
    start_or_resume_interview,
)

router = APIRouter(prefix="/ai-match", tags=["AI Wavelength Match"])


@router.get("", response_model=AIMatchDashboardOut)
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_ai_match_dashboard(db, current_user)


@router.post("/interview/start", response_model=AIInterviewOut)
async def start_interview(
    reset: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await start_or_resume_interview(db, current_user, reset=reset)


@router.post(
    "/interview/reply",
    response_model=AIInterviewOut,
    dependencies=[Depends(limit_requests("ai_interview_reply", max_requests=40, window_seconds=60))],
)
async def post_interview_reply(
    payload: InterviewReplyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await reply_to_interview(db, current_user, payload.message)


@router.post("/interview/complete", response_model=AIInterviewOut)
async def finish_interview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await complete_interview(db, current_user)


@router.post("/generate-weekly", response_model=WeeklyAIMatchOut)
async def create_weekly_match(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await generate_weekly_ai_match(db, current_user)
