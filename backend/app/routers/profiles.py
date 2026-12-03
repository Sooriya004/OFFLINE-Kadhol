from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.security import is_adult, quantize_coordinates
from app.database.connection import get_db
from app.database.models import Interest, Profile, ProfilePhoto, ProfilePrompt, User
from app.schemas.profile import (
    InterestOut,
    LocationConsentUpdate,
    MeProfileOut,
    PhotoReorderRequest,
    ProfilePhotoOut,
    ProfilePublicOut,
    ProfileUpsertRequest,
)
from app.services.matching_service import (
    GLOBAL_AREA_COORDS,
    get_blocked_user_ids,
    resolve_location_coords,
    serialize_me_profile,
    serialize_public_profile,
)
from app.services.storage_service import StorageService

router = APIRouter(prefix="/profiles", tags=["Profiles"])

CURATED_PROMPT_SUGGESTIONS = [
    "My ideal Sunday morning looks like...",
    "A neighborhood spot I keep coming back to...",
    "The quickest way to win me over is...",
    "I could talk for hours about...",
    "A book, album, or film that changed how I think...",
    "Two truths and a gentle exaggeration...",
    "What I am looking forward to doing offline this month...",
    "My most strongly held food opinion...",
]


@router.get("/interests", response_model=List[InterestOut])
def list_interests(db: Session = Depends(get_db)):
    rows = db.execute(select(Interest).order_by(Interest.category, Interest.name)).scalars().all()
    return [InterestOut(id=r.id, name=r.name, category=r.category) for r in rows]


@router.get("/prompts/suggestions", response_model=List[str])
def list_prompt_suggestions():
    return CURATED_PROMPT_SUGGESTIONS


@router.get("/neighborhoods")
def list_suggested_areas():
    return [
        {"name": name, "approximate_latitude": lat, "approximate_longitude": lng}
        for name, (lat, lng) in GLOBAL_AREA_COORDS.items()
    ]


@router.get("/me", response_model=MeProfileOut)
def get_my_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return serialize_me_profile(db, current_user)


@router.put("/me", response_model=MeProfileOut)
def upsert_my_profile(
    payload: ProfileUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = current_user.profile
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile record missing.")

    if payload.date_of_birth is not None:
        if not is_adult(payload.date_of_birth):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Members must be at least 18 years old.",
            )
        profile.date_of_birth = payload.date_of_birth

    lat, lng = resolve_location_coords(
        payload.location,
        payload.approximate_latitude,
        payload.approximate_longitude,
        allow_remote=True,
    )
    q_lat, q_lng = quantize_coordinates(lat, lng)

    profile.display_name = payload.display_name.strip()
    profile.bio = payload.bio.strip()
    profile.gender = payload.gender.strip()
    profile.pronouns = payload.pronouns.strip() if payload.pronouns else None
    profile.interested_in = payload.interested_in.strip()
    profile.location = payload.location.strip()
    profile.hometown = payload.hometown.strip() if payload.hometown else None
    profile.height_cm = payload.height_cm
    profile.education_level = payload.education_level.strip() if payload.education_level else None
    profile.languages = payload.languages.strip() if payload.languages else None
    profile.drinking = payload.drinking.strip() if payload.drinking else None
    profile.smoking = payload.smoking.strip() if payload.smoking else None
    profile.exercise = payload.exercise.strip() if payload.exercise else None
    profile.pets = payload.pets.strip() if payload.pets else None
    profile.family_plans = payload.family_plans.strip() if payload.family_plans else None
    profile.approximate_latitude = q_lat
    profile.approximate_longitude = q_lng
    profile.location_sharing_consent = payload.location_sharing_consent
    profile.relationship_intention = payload.relationship_intention.strip()
    profile.occupation_or_college = payload.occupation_or_college.strip() if payload.occupation_or_college else None
    profile.preferred_age_min = payload.preferred_age_min
    profile.preferred_age_max = payload.preferred_age_max
    profile.preferred_max_distance_km = payload.preferred_max_distance_km
    profile.onboarding_completed = payload.onboarding_completed

    # Update interests cleanly
    cleaned_names = list(dict.fromkeys([name.strip() for name in payload.interest_names if name.strip()]))
    interest_objs: List[Interest] = []
    for name in cleaned_names:
        existing_int = db.execute(select(Interest).where(Interest.name == name)).scalar_one_or_none()
        if not existing_int:
            existing_int = Interest(name=name, category="custom")
            db.add(existing_int)
            db.flush()
        interest_objs.append(existing_int)
    current_user.interests = interest_objs

    # Replace prompts cleanly
    for old_prompt in list(current_user.prompts):
        db.delete(old_prompt)
    db.flush()
    for idx, pr in enumerate(payload.prompts):
        db.add(
            ProfilePrompt(
                user_id=current_user.id,
                question=pr.question.strip(),
                answer=pr.answer.strip(),
                display_order=idx,
            )
        )

    db.commit()
    db.refresh(current_user)
    return serialize_me_profile(db, current_user)


@router.patch("/me/location-consent", response_model=MeProfileOut)
def update_location_consent(
    payload: LocationConsentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
    current_user.profile.location_sharing_consent = payload.location_sharing_consent
    db.commit()
    db.refresh(current_user)
    return serialize_me_profile(db, current_user)


@router.post("/me/photos", response_model=ProfilePhotoOut, status_code=status.HTTP_201_CREATED)
async def upload_profile_photo(
    file: UploadFile = File(...),
    caption: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing_count = len(current_user.photos)
    if existing_count >= 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You can upload up to 6 profile photographs.",
        )

    storage = StorageService()
    storage_path = await storage.save_profile_photo(current_user.id, file)

    photo = ProfilePhoto(
        user_id=current_user.id,
        storage_path=storage_path,
        caption=caption.strip()[:140] if caption else None,
        display_order=existing_count,
    )
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return ProfilePhotoOut(
        id=photo.id,
        url=photo.storage_path,
        caption=photo.caption,
        display_order=photo.display_order,
    )


@router.delete("/me/photos/{photo_id}", status_code=status.HTTP_200_OK)
def delete_profile_photo(
    photo_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    photo = db.get(ProfilePhoto, photo_id)
    if not photo or photo.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found.")

    StorageService().delete_local_if_applicable(photo.storage_path)
    db.delete(photo)
    db.flush()

    remaining = db.execute(
        select(ProfilePhoto).where(ProfilePhoto.user_id == current_user.id).order_by(ProfilePhoto.display_order)
    ).scalars().all()
    for idx, item in enumerate(remaining):
        item.display_order = idx

    db.commit()
    return {"message": "Photo removed."}


@router.put("/me/photos/reorder", response_model=List[ProfilePhotoOut])
def reorder_photos(
    payload: PhotoReorderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    owned = {p.id: p for p in current_user.photos}
    if set(payload.photo_ids) != set(owned.keys()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Photo IDs mismatch.")
    for idx, pid in enumerate(payload.photo_ids):
        owned[pid].display_order = idx
    db.commit()
    return [
        ProfilePhotoOut(id=owned[pid].id, url=owned[pid].storage_path, caption=owned[pid].caption, display_order=idx)
        for idx, pid in enumerate(payload.photo_ids)
    ]


@router.get("/{user_id}", response_model=ProfilePublicOut)
def get_user_profile(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user_id != current_user.id:
        blocked = get_blocked_user_ids(db, current_user.id)
        if user_id in blocked:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not available.")

    target = db.get(User, user_id)
    if not target or not target.is_active or not target.profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
    return serialize_public_profile(db, target, viewer_profile=current_user.profile)
