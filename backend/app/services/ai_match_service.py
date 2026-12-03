from datetime import datetime, timedelta, timezone
import json
from typing import Dict, List, Optional

from fastapi import HTTPException, status
import httpx
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import calculate_age, haversine_km
from app.database.models import AIInterview, Match, Profile, User, WeeklyAIMatch
from app.schemas.ai_match import AIMatchDashboardOut, AIInterviewOut, InterviewMessage, WeeklyAIMatchOut
from app.services.matching_service import get_blocked_user_ids, serialize_public_profile

_INTERVIEW_SYSTEM_PROMPT = (
    "You are OFFLINE's Wavelength Guide — a perceptive, deeply empathetic conversationalist helping someone "
    "reflect on who they genuinely are and what kind of real-world partner feels effortless to be around.\n"
    "Tone & Style:\n"
    "- Speak like a warm, observant close friend paired with the gentle curiosity of a thoughtful therapist.\n"
    "- NEVER sound like a survey, HR screen, or checklist. Do not number questions or ask multiple questions at once.\n"
    "- Keep each turn concise (2–4 natural sentences max): first warmly reflect or notice something real in what they shared, "
    "then offer ONE unhurried, open question that invites honesty about their inner rhythm, creative/everyday joys, "
    "emotional needs, communication style, or ideal shared life.\n"
    "- Avoid clichés and over-flattery; aim for quiet human recognition."
)

_FALLBACK_QUESTIONS = [
    "Think of a recent day that left you feeling quietly energized — what were you doing, and who (if anyone) was around?",
    "When you really click with someone new, what happens in the first hour of talking that tells you they're on your wavelength?",
    "On a tired weekday evening vs. a wide-open Sunday, what does comforting companionship look like for you?",
    "Is there a small habit, value, or way someone treats people that makes you instantly trust them?",
]


def _serialize_interview(row: AIInterview) -> AIInterviewOut:
    msgs: List[InterviewMessage] = []
    for item in row.transcript or []:
        try:
            msgs.append(InterviewMessage.model_validate(item))
        except Exception:
            continue
    return AIInterviewOut(
        id=row.id,
        status=row.status,
        turn_count=row.turn_count,
        transcript=msgs,
        summary_narrative=row.summary_narrative,
        extracted_traits=row.extracted_traits or {},
        updated_at=row.updated_at,
    )


def _serialize_weekly_match(db: Session, viewer: User, row: WeeklyAIMatch) -> Optional[WeeklyAIMatchOut]:
    cand = db.get(User, row.matched_user_id)
    if not cand or not cand.is_active or not cand.profile:
        return None
    reasons = [str(r) for r in (row.reasons or [])]
    return WeeklyAIMatchOut(
        id=row.id,
        matched_user=serialize_public_profile(db, cand, viewer_profile=viewer.profile, compatibility_reasons=reasons[:3]),
        compatibility_score=round(float(row.compatibility_score), 1),
        frequency_headline=row.frequency_headline,
        reasons=reasons,
        status=row.status,
        created_at=row.created_at,
        next_eligible_at=row.next_eligible_at,
    )


def _profile_snapshot(user: User) -> dict:
    p = user.profile
    return {
        "name": p.display_name if p else "Member",
        "age": calculate_age(p.date_of_birth) if p else None,
        "location": p.location if p else "",
        "occupation": p.occupation_or_college if p else "",
        "intention": p.relationship_intention if p else "",
        "bio": p.bio if p else "",
        "interests": [i.name for i in user.interests],
        "prompts": [{"q": pr.question, "a": pr.answer} for pr in user.prompts[:3]],
    }


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def get_ai_match_dashboard(db: Session, user: User) -> AIMatchDashboardOut:
    settings = get_settings()
    interview = db.execute(select(AIInterview).where(AIInterview.user_id == user.id)).scalar_one_or_none()
    latest_row = db.execute(
        select(WeeklyAIMatch)
        .where(WeeklyAIMatch.user_id == user.id)
        .order_by(WeeklyAIMatch.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    latest_out = _serialize_weekly_match(db, user, latest_row) if latest_row else None
    now = datetime.now(timezone.utc)
    eligible = True
    next_at: Optional[datetime] = None
    days_remaining = 0

    if latest_row and latest_row.next_eligible_at:
        next_at = _as_utc(latest_row.next_eligible_at)
        if now < next_at:
            eligible = False
            delta_seconds = (next_at - now).total_seconds()
            days_remaining = max(1, int((delta_seconds + 86399) // 86400))

    return AIMatchDashboardOut(
        interview=_serialize_interview(interview) if interview else None,
        latest_match=latest_out,
        is_eligible_for_free_match=eligible,
        next_free_match_at=next_at,
        days_remaining=days_remaining if not eligible else 0,
    )


async def _call_gemini_chat(prompt: str, temperature: float = 0.75) -> Optional[str]:
    settings = get_settings()
    api_key = settings.GEMINI_API_KEY.strip()
    if not api_key or settings.ENVIRONMENT == "test":
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": 1024,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code >= 400:
                return None
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None


async def _call_gemini_json(prompt: str, schema: dict, temperature: float = 0.4) -> Optional[dict]:
    settings = get_settings()
    api_key = settings.GEMINI_API_KEY.strip()
    if not api_key or settings.ENVIRONMENT == "test":
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": schema,
            "temperature": temperature,
            "maxOutputTokens": 1200,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    try:
        async with httpx.AsyncClient(timeout=35.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code >= 400:
                return None
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text)
    except Exception:
        return None


async def start_or_resume_interview(db: Session, user: User, reset: bool = False) -> AIInterviewOut:
    existing = db.execute(select(AIInterview).where(AIInterview.user_id == user.id)).scalar_one_or_none()
    if existing and not reset:
        return _serialize_interview(existing)
    if existing and reset:
        db.delete(existing)
        db.flush()

    snap = _profile_snapshot(user)
    opening_prompt = (
        f"{_INTERVIEW_SYSTEM_PROMPT}\n\n"
        f"You are starting a calm first conversation with {snap['name']}.\n"
        f"Their quick setup context: {json.dumps(snap)}\n"
        "Greet them warmly by first name in 2-3 unhurried sentences. Lightly acknowledge one hint of what makes them interesting "
        "(without sounding creepy or reciting fields) and ask ONE natural opening question to begin exploring their real wavelength."
    )
    opening_text = await _call_gemini_chat(opening_prompt, temperature=0.8)
    if not opening_text:
        interests_hint = snap["interests"][0] if snap["interests"] else "quiet evenings out"
        opening_text = (
            f"Hey {snap['name']}, take a breath — no rapid-fire prompts here. "
            f"Seeing {interests_hint} on your profile got me curious: what does a genuinely restorative, happy Saturday look like for you when nobody is asking for anything?"
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    row = AIInterview(
        user_id=user.id,
        status="in_progress",
        turn_count=0,
        transcript=[{"role": "assistant", "content": opening_text, "created_at": now_iso}],
        extracted_traits={},
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize_interview(row)


async def reply_to_interview(db: Session, user: User, message: str) -> AIInterviewOut:
    row = db.execute(select(AIInterview).where(AIInterview.user_id == user.id)).scalar_one_or_none()
    if not row:
        await start_or_resume_interview(db, user, reset=False)
        row = db.execute(select(AIInterview).where(AIInterview.user_id == user.id)).scalar_one()

    now_iso = datetime.now(timezone.utc).isoformat()
    transcript = list(row.transcript or [])
    transcript.append({"role": "user", "content": message.strip(), "created_at": now_iso})
    row.turn_count = (row.turn_count or 0) + 1
    if row.status == "completed":
        row.status = "in_progress"

    snap = _profile_snapshot(user)
    history_text = "\n".join(
        f"{'Guide' if item['role'] == 'assistant' else snap['name']}: {item['content']}"
        for item in transcript[-10:]
    )
    prompt = (
        f"{_INTERVIEW_SYSTEM_PROMPT}\n\n"
        f"Member context: {json.dumps(snap)}\n"
        f"Turn count so far: {row.turn_count} user messages.\n"
        f"Conversation so far:\n{history_text}\n\n"
        "Respond as the Guide in 2–4 natural, warm sentences. Reflect briefly on what they just revealed, "
        "and gently open the next layer (e.g., emotional pacing, how they connect on a date, creative/curiosity sparks, "
        "or what makes someone feel genuinely safe and exciting to be around). Ask only ONE question."
    )
    reply_text = await _call_gemini_chat(prompt, temperature=0.78)
    if not reply_text:
        fallback_q = _FALLBACK_QUESTIONS[min(row.turn_count - 1, len(_FALLBACK_QUESTIONS) - 1)]
        reply_text = f"That says a lot about how thoughtfully you move through things. {fallback_q}"

    transcript.append(
        {"role": "assistant", "content": reply_text, "created_at": datetime.now(timezone.utc).isoformat()}
    )
    row.transcript = transcript
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)
    return _serialize_interview(row)


async def complete_interview(db: Session, user: User) -> AIInterviewOut:
    row = db.execute(select(AIInterview).where(AIInterview.user_id == user.id)).scalar_one_or_none()
    if not row or row.turn_count < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Share at least one thoughtful reply before distilling your wavelength portrait.",
        )

    snap = _profile_snapshot(user)
    user_lines = [item["content"] for item in (row.transcript or []) if item.get("role") == "user"]
    full_dialogue = "\n".join(
        f"{'Guide' if item['role'] == 'assistant' else snap['name']}: {item['content']}"
        for item in (row.transcript or [])
    )

    schema = {
        "type": "OBJECT",
        "properties": {
            "summary_narrative": {"type": "STRING"},
            "social_energy": {"type": "STRING"},
            "communication_style": {"type": "STRING"},
            "core_values": {"type": "ARRAY", "items": {"type": "STRING"}},
            "keywords": {"type": "ARRAY", "items": {"type": "STRING"}},
        },
        "required": ["summary_narrative", "social_energy", "communication_style", "core_values", "keywords"],
    }
    prompt = (
        "Distill this person's Wavelength conversation into a warm, perceptive dating personality portrait.\n"
        f"Profile setup: {json.dumps(snap)}\n"
        f"Transcript:\n{full_dialogue}\n\n"
        "Rules:\n"
        "- summary_narrative: 2–3 human, deeply accurate sentences in second person ('You...') capturing how they connect and live.\n"
        "- social_energy: pick ONE of 'quiet_reflective', 'balanced_warm', or 'curious_outgoing'.\n"
        "- communication_style: concise 2-5 word phrase.\n"
        "- core_values: 3 to 5 clear short value phrases.\n"
        "- keywords: 5 to 8 lowercase descriptor tags capturing hobbies, vibe, and emotional pace."
    )
    distilled = await _call_gemini_json(prompt, schema=schema, temperature=0.35)
    if not distilled:
        combined_text = " ".join(user_lines).lower()
        energy = (
            "quiet_reflective"
            if any(w in combined_text for w in ("quiet", "calm", "book", "coffee", "introvert", "walk"))
            else "balanced_warm"
        )
        keywords = list(dict.fromkeys([i.lower() for i in snap["interests"][:5]] + ["intentional", "curious", "warm"]))
        distilled = {
            "summary_narrative": (
                f"You gravitate toward unhurried, genuine presence over surface-level small talk, "
                f"bringing warmth and curiosity around {' & '.join(snap['interests'][:2]) or 'everyday moments'}. "
                "You connect best with people who notice details and turn conversations into shared memories."
            ),
            "social_energy": energy,
            "communication_style": "Thoughtful & unhurried",
            "core_values": ["Emotional honesty", "Curiosity", "Real-world presence"],
            "keywords": keywords[:8],
        }

    row.summary_narrative = str(distilled.get("summary_narrative", "")).strip()
    row.extracted_traits = {
        "social_energy": distilled.get("social_energy", "balanced_warm"),
        "communication_style": distilled.get("communication_style", "Warm & attentive"),
        "core_values": distilled.get("core_values", []),
        "keywords": [str(k).lower() for k in distilled.get("keywords", [])],
    }
    row.status = "completed"
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)
    return _serialize_interview(row)


def _gender_ok(pref: str, gender: str) -> bool:
    p = pref.strip().lower()
    g = gender.strip().lower()
    if p in ("everyone", "all", "any", ""):
        return True
    if p in ("women", "woman", "female"):
        return g in ("woman", "female", "women")
    if p in ("men", "man", "male"):
        return g in ("man", "male", "men")
    return p == g


async def generate_weekly_ai_match(db: Session, user: User) -> WeeklyAIMatchOut:
    settings = get_settings()
    my_interview = db.execute(
        select(AIInterview).where(AIInterview.user_id == user.id, AIInterview.status == "completed")
    ).scalar_one_or_none()
    if not my_interview:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Finish your Wavelength conversation first so we can sense who aligns with your rhythm.",
        )

    now = datetime.now(timezone.utc)
    latest = db.execute(
        select(WeeklyAIMatch)
        .where(WeeklyAIMatch.user_id == user.id)
        .order_by(WeeklyAIMatch.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    if latest and latest.next_eligible_at:
        next_at = _as_utc(latest.next_eligible_at)
        if now < next_at:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Your free weekly Wavelength Match refreshes on {next_at.strftime('%b %d')}. "
                    "We space introductions a week apart so each connection gets real attention."
                ),
            )

    viewer_profile = user.profile
    if not viewer_profile:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Complete your profile setup first.")

    blocked_ids = get_blocked_user_ids(db, user.id)
    matched_rows = db.execute(
        select(Match).where(or_(Match.user1_id == user.id, Match.user2_id == user.id))
    ).scalars().all()
    matched_ids = {m.user2_id if m.user1_id == user.id else m.user1_id for m in matched_rows}
    prior_weekly_ids = set(
        db.execute(select(WeeklyAIMatch.matched_user_id).where(WeeklyAIMatch.user_id == user.id)).scalars().all()
    )
    excluded = blocked_ids | matched_ids | {user.id}

    candidates = db.execute(
        select(User)
        .join(Profile, Profile.user_id == User.id)
        .where(
            User.is_active.is_(True),
            User.age_verified_18_plus.is_(True),
            Profile.onboarding_completed.is_(True),
            User.id.notin_(excluded),
        )
    ).scalars().all()

    cand_interviews = {
        row.user_id: row
        for row in db.execute(select(AIInterview).where(AIInterview.status == "completed")).scalars().all()
    }

    my_traits = my_interview.extracted_traits or {}
    my_kw = {str(k).lower() for k in my_traits.get("keywords", [])}
    my_vals = {str(v).lower() for v in my_traits.get("core_values", [])}
    my_interests = {i.name.lower() for i in user.interests}

    ranked: List[tuple[float, User, Optional[AIInterview]]] = []
    for cand in candidates:
        prof = cand.profile
        if not prof:
            continue
        if not _gender_ok(viewer_profile.interested_in, prof.gender):
            continue
        if not _gender_ok(prof.interested_in, viewer_profile.gender):
            continue

        dist_km = haversine_km(
            viewer_profile.approximate_latitude,
            viewer_profile.approximate_longitude,
            prof.approximate_latitude,
            prof.approximate_longitude,
        )
        if dist_km is not None and dist_km > max(viewer_profile.preferred_max_distance_km, 100):
            continue

        c_int = cand_interviews.get(cand.id)
        score = 62.0
        shared_ints = len(my_interests & {i.name.lower() for i in cand.interests})
        score += min(shared_ints, 5) * 3.8
        if prof.relationship_intention == viewer_profile.relationship_intention:
            score += 5.5
        if c_int and c_int.extracted_traits:
            ct = c_int.extracted_traits
            c_kw = {str(k).lower() for k in ct.get("keywords", [])}
            c_vals = {str(v).lower() for v in ct.get("core_values", [])}
            score += min(len(my_kw & c_kw), 5) * 3.2
            score += min(len(my_vals & c_vals), 3) * 2.5
            if ct.get("social_energy") == my_traits.get("social_energy"):
                score += 4.5
        if cand.id in prior_weekly_ids:
            score -= 12.0  # Strongly favor fresh weekly suggestions

        ranked.append((min(96.0, score), cand, c_int))

    if not ranked:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No compatible wavelength profiles found nearby yet — widen your distance or check back soon.",
        )

    ranked.sort(key=lambda item: item[0], reverse=True)
    best_score, chosen_user, chosen_interview = ranked[0]

    schema = {
        "type": "OBJECT",
        "properties": {
            "frequency_headline": {"type": "STRING"},
            "reasons": {"type": "ARRAY", "items": {"type": "STRING"}},
        },
        "required": ["frequency_headline", "reasons"],
    }
    p1 = {**_profile_snapshot(user), "wavelength_summary": my_interview.summary_narrative, "traits": my_traits}
    p2 = {
        **_profile_snapshot(chosen_user),
        "wavelength_summary": chosen_interview.summary_narrative if chosen_interview else "",
        "traits": chosen_interview.extracted_traits if chosen_interview else {},
    }
    prompt = (
        "You are OFFLINE's compatibility curator. Explain why these two real-world people share a rare wavelength "
        "and could genuinely build something lasting offline.\n"
        f"Person A: {json.dumps(p1)}\n"
        f"Person B: {json.dumps(p2)}\n\n"
        "Return JSON:\n"
        "- frequency_headline: 1 vivid, heartfelt sentence summarizing why they operate on the same frequency.\n"
        "- reasons: 4 specific, grounded bullet points (each 1-2 sentences) naming actual shared interests, "
        "emotional pacing, values, and what an unhurried afternoon together would feel like."
    )
    explained = await _call_gemini_json(prompt, schema=schema, temperature=0.55)
    if not explained:
        shared_names = [
            i.name for i in chosen_user.interests if i.name.lower() in my_interests
        ]
        chosen_name = chosen_user.profile.display_name if chosen_user.profile else "They"
        reasons = [
            (
                f"You both light up around {', '.join(shared_names[:3])}, giving your first afternoon together natural momentum without forced icebreakers."
                if shared_names
                else f"You share complementary curiosities across {chosen_user.profile.occupation_or_college or 'creative everyday life'}, keeping conversation fresh."
            ),
            f"Both of you are looking for {chosen_user.profile.relationship_intention.replace('_', ' ')} with clear emotional pacing rather than endless texting.",
            f"{chosen_name} carries a similar social cadence ({(chosen_interview.extracted_traits or {}).get('communication_style', 'thoughtful and warm') if chosen_interview else 'attentive and unhurried'}), making silence feel comfortable too.",
            f"Their reflection on \"{(chosen_user.prompts[0].question if chosen_user.prompts else 'everyday life')}\" echoes the values you shared in your conversation.",
        ]
        explained = {
            "frequency_headline": f"An unhurried, grounded wavelength built on curiosity, warmth, and real-world presence.",
            "reasons": reasons,
        }

    next_eligible = now + timedelta(days=settings.AI_MATCH_COOLDOWN_DAYS)
    record = WeeklyAIMatch(
        user_id=user.id,
        matched_user_id=chosen_user.id,
        compatibility_score=round(float(best_score), 1),
        frequency_headline=str(explained.get("frequency_headline", "Aligned on values and emotional pace.")).strip(),
        reasons=[str(r).strip() for r in explained.get("reasons", [])][:5],
        status="active",
        next_eligible_at=next_eligible,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    out = _serialize_weekly_match(db, user, record)
    assert out is not None
    return out
