from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.rate_limit import limit_requests
from app.core.security import create_access_token, hash_password, is_adult, verify_password
from app.database.connection import get_db
from app.database.models import Profile, User
from app.schemas.auth import AuthResponse, DeleteAccountRequest, LoginRequest, RegisterRequest, UserSummary
from app.services.storage_service import StorageService

router = APIRouter(prefix="/auth", tags=["Auth"])


def _to_user_summary(user: User) -> UserSummary:
    onboarding_done = bool(user.profile and user.profile.onboarding_completed)
    return UserSummary(
        id=user.id,
        email=user.email,
        age_verified_18_plus=user.age_verified_18_plus,
        onboarding_completed=onboarding_done,
        created_at=user.created_at,
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_requests("auth_register", max_requests=15, window_seconds=60))],
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if not is_adult(payload.date_of_birth):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OFFLINE is strictly for adults aged 18 and above.",
        )

    email_norm = payload.email.strip().lower()
    existing = db.execute(select(User).where(User.email == email_norm)).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    now = datetime.now(timezone.utc)
    user = User(
        email=email_norm,
        password_hash=hash_password(payload.password),
        auth_provider="local",
        is_active=True,
        age_verified_18_plus=True,
        accepted_terms_at=now,
        accepted_privacy_at=now,
    )
    db.add(user)
    db.flush()

    profile = Profile(
        user_id=user.id,
        display_name=payload.display_name.strip(),
        date_of_birth=payload.date_of_birth,
        bio="",
        gender=payload.gender.strip(),
        interested_in="everyone",
        location="",
        approximate_latitude=None,
        approximate_longitude=None,
        relationship_intention="meaningful_dating",
        onboarding_completed=False,
    )
    db.add(profile)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=_to_user_summary(user))


@router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(limit_requests("auth_login", max_requests=25, window_seconds=60))],
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    user = db.execute(select(User).where(User.email == email_norm)).scalar_one_or_none()
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated.")

    token = create_access_token(user.id, user.email)
    return AuthResponse(access_token=token, user=_to_user_summary(user))


@router.get("/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user)):
    return _to_user_summary(current_user)


@router.delete("/account", status_code=status.HTTP_200_OK)
def delete_account(
    payload: DeleteAccountRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.confirm_text.strip().upper() != "DELETE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please confirm account deletion by passing confirm_text='DELETE'.",
        )

    storage = StorageService()
    for photo in current_user.photos:
        storage.delete_local_if_applicable(photo.storage_path)

    db.delete(current_user)
    db.commit()
    return {"message": "Your account and personal data have been permanently deleted."}
