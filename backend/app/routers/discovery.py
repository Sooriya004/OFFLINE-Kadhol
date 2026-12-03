from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.database.models import User
from app.schemas.profile import ProfilePublicOut
from app.services.matching_service import discover_compatible_profiles

router = APIRouter(prefix="/discovery", tags=["Discover"])


@router.get("", response_model=List[ProfilePublicOut])
def get_discovery_feed(
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    intention: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return discover_compatible_profiles(
        db,
        current_user=current_user,
        limit=limit,
        offset=offset,
        intention_filter=intention,
    )
