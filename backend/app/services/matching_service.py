from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Set

from fastapi import HTTPException, status
import httpx
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import calculate_age, haversine_km, quantize_coordinates
from app.database.models import (
    AIInterview,
    Block,
    Conversation,
    Interest,
    Like,
    Match,
    Profile,
    ProfilePhoto,
    ProfilePrompt,
    User,
)
from app.schemas.discovery import (
    ConversationBriefOut,
    DailyNoteQuotaOut,
    IncomingLikeOut,
    LikeCreateRequest,
    LikeOut,
    LikeRespondResponse,
    MatchBriefOut,
)
from app.schemas.profile import InterestOut, MeProfileOut, ProfilePhotoOut, ProfilePromptOut, ProfilePublicOut


GLOBAL_AREA_COORDS: Dict[str, tuple[float, float]] = {
    "Velachery, Chennai": (12.98, 80.22),
    "Anna Nagar, Chennai": (13.09, 80.21),
    "Nungambakkam, Chennai": (13.06, 80.24),
    "Besant Nagar, Chennai": (13.00, 80.27),
    "Adyar, Chennai": (13.00, 80.26),
    "Mylapore, Chennai": (13.03, 80.27),
    "Alwarpet, Chennai": (13.03, 80.25),
    "T. Nagar, Chennai": (13.04, 80.23),
    "Thiruvanmiyur, Chennai": (12.98, 80.26),
    "OMR / Thoraipakkam, Chennai": (12.94, 80.23),
    "Kilpauk, Chennai": (13.08, 80.24),
    "Guindy, Chennai": (13.01, 80.22),
    "Royapettah, Chennai": (13.05, 80.26),
    "Porur, Chennai": (13.04, 80.16),
    "Indiranagar, Bengaluru": (12.97, 77.64),
    "Koramangala, Bengaluru": (12.93, 77.62),
    "Bandra, Mumbai": (19.06, 72.83),
    "Hauz Khas, New Delhi": (28.55, 77.20),
    "Jubilee Hills, Hyderabad": (17.43, 78.41),
    "Koregaon Park, Pune": (18.54, 73.89),
    "Fort Kochi, Kochi": (9.97, 76.24),
    "Park Street, Kolkata": (22.55, 88.35),
    "Shoreditch, London": (51.52, -0.08),
    "Brooklyn, New York": (40.68, -73.94),
    "Mission District, San Francisco": (37.76, -122.42),
    "Tiong Bahru, Singapore": (1.29, 103.83),
}

_GEOCODE_CACHE: Dict[str, tuple[float, float]] = {}


def resolve_location_coords(
    location: str,
    lat: Optional[float],
    lng: Optional[float],
    allow_remote: bool = False,
) -> tuple[Optional[float], Optional[float]]:
    if lat is not None and lng is not None:
        return quantize_coordinates(lat, lng)
    cleaned = location.strip()
    if not cleaned:
        return None, None
    lowered = cleaned.lower()

    if lowered in _GEOCODE_CACHE:
        return _GEOCODE_CACHE[lowered]

    for area, coords in GLOBAL_AREA_COORDS.items():
        area_l = area.lower()
        city_part = area_l.split(",")[-1].strip()
        neighborhood_part = area_l.split(",")[0].strip()
        if lowered == area_l or neighborhood_part in lowered or (len(lowered) >= 4 and lowered == city_part):
            _GEOCODE_CACHE[lowered] = coords
            return coords

    settings = get_settings()
    if allow_remote and settings.ENVIRONMENT != "test":
        try:
            with httpx.Client(
                timeout=4.0,
                headers={"User-Agent": "OFFLINE-DatingApp/1.0"},
            ) as client:
                resp = client.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={"q": cleaned, "format": "json", "limit": 1},
                )
                if resp.status_code == 200:
                    rows = resp.json()
                    if rows:
                        q_lat, q_lng = quantize_coordinates(float(rows[0]["lat"]), float(rows[0]["lon"]))
                        if q_lat is not None and q_lng is not None:
                            _GEOCODE_CACHE[lowered] = (q_lat, q_lng)
                            return q_lat, q_lng
        except Exception:
            pass

    return None, None


# Backwards-compatible alias
def resolve_chennai_coords(location: str, lat: Optional[float], lng: Optional[float]) -> tuple[Optional[float], Optional[float]]:
    return resolve_location_coords(location, lat, lng, allow_remote=False)


def get_blocked_user_ids(db: Session, user_id: str) -> Set[str]:
    rows = db.execute(
        select(Block).where(or_(Block.blocker_id == user_id, Block.blocked_id == user_id))
    ).scalars().all()
    blocked: Set[str] = set()
    for row in rows:
        blocked.add(row.blocked_id if row.blocker_id == user_id else row.blocker_id)
    return blocked


def serialize_public_profile(
    db: Session,
    target_user: User,
    viewer_profile: Optional[Profile] = None,
    compatibility_reasons: Optional[List[str]] = None,
) -> ProfilePublicOut:
    profile = target_user.profile
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")

    distance_km = None
    if viewer_profile and viewer_profile.approximate_latitude and profile.approximate_latitude:
        distance_km = haversine_km(
            viewer_profile.approximate_latitude,
            viewer_profile.approximate_longitude,
            profile.approximate_latitude,
            profile.approximate_longitude,
        )

    photos = [
        ProfilePhotoOut(id=p.id, url=p.storage_path, caption=p.caption, display_order=p.display_order)
        for p in sorted(target_user.photos, key=lambda x: x.display_order)
    ]
    prompts = [
        ProfilePromptOut(id=pr.id, question=pr.question, answer=pr.answer, display_order=pr.display_order)
        for pr in sorted(target_user.prompts, key=lambda x: x.display_order)
    ]
    interests = [
        InterestOut(id=i.id, name=i.name, category=i.category)
        for i in sorted(target_user.interests, key=lambda x: x.name)
    ]

    return ProfilePublicOut(
        user_id=target_user.id,
        display_name=profile.display_name,
        age=calculate_age(profile.date_of_birth),
        bio=profile.bio,
        gender=profile.gender,
        pronouns=profile.pronouns,
        interested_in=profile.interested_in,
        location=profile.location,
        hometown=profile.hometown,
        height_cm=profile.height_cm,
        education_level=profile.education_level,
        languages=profile.languages,
        drinking=profile.drinking,
        smoking=profile.smoking,
        exercise=profile.exercise,
        pets=profile.pets,
        family_plans=profile.family_plans,
        approximate_distance_km=distance_km,
        location_sharing_consent=profile.location_sharing_consent,
        relationship_intention=profile.relationship_intention,
        occupation_or_college=profile.occupation_or_college,
        photos=photos,
        prompts=prompts,
        interests=interests,
        compatibility_reasons=compatibility_reasons or [],
    )


def serialize_me_profile(db: Session, user: User) -> MeProfileOut:
    pub = serialize_public_profile(db, user, viewer_profile=None)
    profile = user.profile
    assert profile is not None
    return MeProfileOut(
        **pub.model_dump(),
        date_of_birth=profile.date_of_birth,
        preferred_age_min=profile.preferred_age_min,
        preferred_age_max=profile.preferred_age_max,
        preferred_max_distance_km=profile.preferred_max_distance_km,
        onboarding_completed=profile.onboarding_completed,
        updated_at=profile.updated_at,
    )


def _gender_matches(viewer_pref: str, candidate_gender: str) -> bool:
    pref = viewer_pref.strip().lower()
    cand = candidate_gender.strip().lower()
    if pref in ("everyone", "all", "any", ""):
        return True
    if pref in ("women", "woman", "female"):
        return cand in ("woman", "female", "women")
    if pref in ("men", "man", "male"):
        return cand in ("man", "male", "men")
    return pref == cand


def discover_compatible_profiles(
    db: Session,
    current_user: User,
    limit: int = 20,
    offset: int = 0,
    intention_filter: Optional[str] = None,
) -> List[ProfilePublicOut]:
    viewer_profile = current_user.profile
    if not viewer_profile:
        return []

    blocked_ids = get_blocked_user_ids(db, current_user.id)

    sent_like_ids = set(
        db.execute(select(Like.receiver_id).where(Like.sender_id == current_user.id)).scalars().all()
    )
    matched_rows = db.execute(
        select(Match).where(or_(Match.user1_id == current_user.id, Match.user2_id == current_user.id))
    ).scalars().all()
    matched_ids = {m.user2_id if m.user1_id == current_user.id else m.user1_id for m in matched_rows}

    excluded_ids = blocked_ids | sent_like_ids | matched_ids | {current_user.id}

    candidates = db.execute(
        select(User)
        .join(Profile, Profile.user_id == User.id)
        .where(
            User.is_active.is_(True),
            User.age_verified_18_plus.is_(True),
            Profile.onboarding_completed.is_(True),
            User.id.notin_(excluded_ids),
        )
    ).scalars().all()

    viewer_interest_names = {i.name.lower() for i in current_user.interests}
    viewer_interview = db.execute(
        select(AIInterview).where(AIInterview.user_id == current_user.id, AIInterview.status == "completed")
    ).scalar_one_or_none()
    viewer_traits = viewer_interview.extracted_traits if viewer_interview else {}

    # Batch-fetch active/paused conversation occupancy and pending incoming likes
    # to counteract superstar-hoarding / popularity loops in dating apps.
    occupied_rows = db.execute(
        select(Match.user1_id, Match.user2_id)
        .join(Conversation, Conversation.match_id == Match.id)
        .where(Conversation.status.in_(["active", "paused"]))
    ).all()
    occupied_counts: Dict[str, int] = {}
    for u1, u2 in occupied_rows:
        occupied_counts[u1] = occupied_counts.get(u1, 0) + 1
        occupied_counts[u2] = occupied_counts.get(u2, 0) + 1

    pending_like_rows = db.execute(
        select(Like.receiver_id, func.count(Like.id))
        .where(Like.status == "pending")
        .group_by(Like.receiver_id)
    ).all()
    pending_counts: Dict[str, int] = {row[0]: int(row[1]) for row in pending_like_rows}

    candidate_interviews = {
        row.user_id: row.extracted_traits or {}
        for row in db.execute(select(AIInterview).where(AIInterview.status == "completed")).scalars().all()
    }

    scored: List[tuple[float, ProfilePublicOut]] = []

    for candidate in candidates:
        prof = candidate.profile
        if not prof:
            continue

        age = calculate_age(prof.date_of_birth)
        if age < viewer_profile.preferred_age_min or age > viewer_profile.preferred_age_max:
            continue

        if not _gender_matches(viewer_profile.interested_in, prof.gender):
            continue
        if not _gender_matches(prof.interested_in, viewer_profile.gender):
            continue

        if intention_filter and prof.relationship_intention != intention_filter:
            continue

        dist_km = haversine_km(
            viewer_profile.approximate_latitude,
            viewer_profile.approximate_longitude,
            prof.approximate_latitude,
            prof.approximate_longitude,
        )
        if dist_km is not None and dist_km > viewer_profile.preferred_max_distance_km:
            continue

        reasons: List[str] = []

        # 1. Shared interests (weighted high for shared offline hobbies)
        shared_names = [i.name for i in candidate.interests if i.name.lower() in viewer_interest_names]
        shared_count = len(shared_names)
        interest_score = min(shared_count, 5) * 2.4
        if shared_names:
            reasons.append(f"Shared interests: {', '.join(shared_names[:3])}")

        # 2. Intent & lifestyle alignment (relationship intention, family, habits, languages)
        intent_score = 0.0
        if prof.relationship_intention == viewer_profile.relationship_intention:
            intent_score += 2.6
            reasons.append("Same dating intention")
        if viewer_profile.family_plans and prof.family_plans and viewer_profile.family_plans == prof.family_plans:
            intent_score += 1.2
        if viewer_profile.drinking and prof.drinking and viewer_profile.drinking == prof.drinking:
            intent_score += 0.5
        if viewer_profile.smoking and prof.smoking and viewer_profile.smoking == prof.smoking:
            intent_score += 0.5
        if viewer_profile.languages and prof.languages:
            v_langs = {x.strip().lower() for x in viewer_profile.languages.split(",") if x.strip()}
            c_langs = {x.strip().lower() for x in prof.languages.split(",") if x.strip()}
            if v_langs & c_langs:
                intent_score += 0.7

        # 3. AI Wavelength resonance (if both completed deeper interview)
        wavelength_score = 0.0
        cand_traits = candidate_interviews.get(candidate.id)
        if viewer_traits and cand_traits:
            v_tags = {str(t).lower() for t in viewer_traits.get("keywords", [])}
            c_tags = {str(t).lower() for t in cand_traits.get("keywords", [])}
            overlap_tags = v_tags & c_tags
            wavelength_score += min(len(overlap_tags), 4) * 1.1
            if viewer_traits.get("social_energy") and viewer_traits.get("social_energy") == cand_traits.get("social_energy"):
                wavelength_score += 1.2
            if wavelength_score >= 1.2:
                reasons.append("High wavelength & conversational alignment")

        # 4. Smooth distance decay
        if dist_km is None:
            proximity_score = 1.2
        else:
            proximity_score = max(0.0, 2.8 - (dist_km * 0.07))
            if dist_km <= 8.0:
                reasons.append(f"~{round(dist_km)} km away")

        # 5. Profile intentionality / completeness
        completeness_score = (
            0.5 * min(len(candidate.prompts), 3)
            + 0.35 * min(len(candidate.photos), 4)
            + (0.5 if len(prof.bio.strip()) >= 30 else 0.0)
        )

        # 6. Capacity & popularity-loop fairness balancing
        cand_slots = candidate.max_chat_slots or 3
        cand_occ = occupied_counts.get(candidate.id, 0)
        cand_pending = pending_counts.get(candidate.id, 0)
        if cand_occ < cand_slots:
            capacity_adjustment = 1.6 - max(0, cand_pending - 4) * 0.35
            if cand_occ == 0:
                reasons.append("Open conversation slot")
        else:
            capacity_adjustment = -2.2 - max(0, cand_pending - 2) * 0.3

        total_score = (
            interest_score
            + intent_score
            + wavelength_score
            + proximity_score
            + completeness_score
            + capacity_adjustment
        )

        scored.append(
            (
                total_score,
                serialize_public_profile(db, candidate, viewer_profile, compatibility_reasons=reasons[:3]),
            )
        )

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[offset : offset + limit]]


def get_daily_note_quota(db: Session, user: User) -> DailyNoteQuotaOut:
    settings = get_settings()
    limit = user.daily_note_limit if user.daily_note_limit and user.daily_note_limit > 0 else settings.DAILY_NOTE_LIMIT
    now_utc = datetime.now(timezone.utc)
    day_start = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    used_today = int(
        db.execute(
            select(func.count(Like.id)).where(
                Like.sender_id == user.id,
                Like.created_at >= day_start,
            )
        ).scalar()
        or 0
    )
    remaining = max(0, limit - used_today)
    return DailyNoteQuotaOut(
        used_today=used_today,
        daily_limit=limit,
        remaining_today=remaining,
        resets_note="Daily note allowance resets every midnight UTC so each note stays thoughtful.",
    )


def send_contextual_like(db: Session, sender: User, payload: LikeCreateRequest) -> LikeOut:
    if payload.receiver_id == sender.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot like your own profile.")

    quota = get_daily_note_quota(db, sender)
    if quota.remaining_today <= 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"You have used all {quota.daily_limit} of today's mindful notes. "
                "Come back tomorrow to send more notes."
            ),
        )

    receiver = db.get(User, payload.receiver_id)
    if not receiver or not receiver.is_active or not receiver.profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found.")

    blocked_ids = get_blocked_user_ids(db, sender.id)
    if payload.receiver_id in blocked_ids:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot interact with this user.")

    existing = db.execute(
        select(Like).where(and_(Like.sender_id == sender.id, Like.receiver_id == payload.receiver_id))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already sent an expression of interest to this person.",
        )

    preview = payload.target_preview
    if not preview and payload.target_id:
        if payload.target_type == "prompt":
            prompt = db.get(ProfilePrompt, payload.target_id)
            if prompt and prompt.user_id == payload.receiver_id:
                preview = prompt.question
        elif payload.target_type == "photo":
            photo = db.get(ProfilePhoto, payload.target_id)
            if photo and photo.user_id == payload.receiver_id:
                preview = photo.caption or "Profile photo"

    like = Like(
        sender_id=sender.id,
        receiver_id=payload.receiver_id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        target_preview=preview,
        comment=payload.comment,
        status="pending",
    )
    db.add(like)
    db.commit()
    db.refresh(like)

    return LikeOut(
        id=like.id,
        sender_id=like.sender_id,
        receiver_id=like.receiver_id,
        target_type=like.target_type,
        target_id=like.target_id,
        target_preview=like.target_preview,
        comment=like.comment,
        status=like.status,
        created_at=like.created_at,
    )


def list_incoming_likes(db: Session, receiver: User) -> List[IncomingLikeOut]:
    blocked_ids = get_blocked_user_ids(db, receiver.id)
    rows = db.execute(
        select(Like)
        .where(Like.receiver_id == receiver.id, Like.status == "pending")
        .order_by(Like.created_at.desc())
    ).scalars().all()

    results: List[IncomingLikeOut] = []
    for like in rows:
        if like.sender_id in blocked_ids:
            continue
        sender = db.get(User, like.sender_id)
        if not sender or not sender.is_active or not sender.profile:
            continue
        results.append(
            IncomingLikeOut(
                like=LikeOut(
                    id=like.id,
                    sender_id=like.sender_id,
                    receiver_id=like.receiver_id,
                    target_type=like.target_type,
                    target_id=like.target_id,
                    target_preview=like.target_preview,
                    comment=like.comment,
                    status=like.status,
                    created_at=like.created_at,
                ),
                sender_profile=serialize_public_profile(db, sender, viewer_profile=receiver.profile),
            )
        )
    return results


def respond_to_incoming_like(
    db: Session, receiver: User, like_id: str, decision: str, start_conversation: bool = True
) -> LikeRespondResponse:
    from app.services.conversation_service import activate_conversation_for_match

    like = db.get(Like, like_id)
    if not like or like.receiver_id != receiver.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incoming interest not found.")
    if like.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"This expression of interest has already been {like.status}.",
        )

    blocked_ids = get_blocked_user_ids(db, receiver.id)
    if like.sender_id in blocked_ids:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot respond to blocked user.")

    like.status = decision
    like.responded_at = datetime.now(timezone.utc)

    match_obj: Optional[Match] = None
    conv_obj = None
    notice: Optional[str] = None

    if decision == "accepted":
        u1, u2 = sorted([like.sender_id, like.receiver_id])
        existing_match = db.execute(
            select(Match).where(Match.user1_id == u1, Match.user2_id == u2)
        ).scalar_one_or_none()
        if existing_match:
            existing_match.status = "active"
            match_obj = existing_match
        else:
            match_obj = Match(
                user1_id=u1,
                user2_id=u2,
                origin_like_id=like.id,
                status="active",
            )
            db.add(match_obj)

    db.commit()
    db.refresh(like)
    if match_obj:
        db.refresh(match_obj)

    if match_obj and start_conversation:
        try:
            conv_obj = activate_conversation_for_match(db, match_obj, receiver.id)
        except HTTPException as exc:
            # Match succeeded, but 3-conversation cap prevented opening chat immediately
            notice = str(exc.detail)

    return LikeRespondResponse(
        like=LikeOut(
            id=like.id,
            sender_id=like.sender_id,
            receiver_id=like.receiver_id,
            target_type=like.target_type,
            target_id=like.target_id,
            target_preview=like.target_preview,
            comment=like.comment,
            status=like.status,
            created_at=like.created_at,
        ),
        match=(
            MatchBriefOut(
                id=match_obj.id,
                user1_id=match_obj.user1_id,
                user2_id=match_obj.user2_id,
                status=match_obj.status,
                created_at=match_obj.created_at,
            )
            if match_obj
            else None
        ),
        conversation=(
            ConversationBriefOut(
                id=conv_obj.id,
                match_id=conv_obj.match_id,
                status=conv_obj.status,
                created_at=conv_obj.created_at,
            )
            if conv_obj
            else None
        ),
        conversation_notice=notice,
    )
