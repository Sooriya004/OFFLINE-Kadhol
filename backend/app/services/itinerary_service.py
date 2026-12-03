import json
import re
from typing import Dict, List, Optional

from fastapi import HTTPException, status
import httpx

from app.core.config import get_settings
from app.core.security import haversine_km
from app.schemas.date_planner import DateItinerary, DatePlanRequest, ItineraryStop
from app.services.places_service import VerifiedPlace, compute_midpoint_hub_async, search_verified_places


def _parse_start_hour(time_range: str) -> int:
    lowered = time_range.lower()
    if "morning" in lowered or "10:00 am" in lowered or "9:00 am" in lowered:
        return 10
    if "afternoon" in lowered or "2:00 pm" in lowered or "3:00 pm" in lowered:
        return 15
    if "7:00 pm" in lowered:
        return 19
    if "5:00 pm" in lowered:
        return 17
    match = re.search(r"(\d{1,2})(?::\d{2})?\s*(am|pm)", lowered)
    if match:
        hour = int(match.group(1))
        ampm = match.group(2)
        if ampm == "pm" and hour != 12:
            hour += 12
        elif ampm == "am" and hour == 12:
            hour = 0
        return hour
    return 18


def _format_hour(hour_24: int) -> str:
    h = hour_24 % 24
    suffix = "AM" if h < 12 else "PM"
    display = h if 1 <= h <= 12 else (12 if h == 0 else h - 12)
    return f"{display}:00 {suffix}"


def _travel_between(prev_place: Optional[VerifiedPlace], curr_place: VerifiedPlace) -> str:
    if not prev_place:
        return "Starting point near your midpoint area"
    dist = haversine_km(prev_place.latitude, prev_place.longitude, curr_place.latitude, curr_place.longitude) or 1.2
    if dist <= 0.9:
        mins = max(4, round(dist * 12))
        return f"~{mins} min walk ({dist} km) from {prev_place.name}"
    mins = max(6, round(dist * 3.2))
    return f"~{mins} min auto/cab ({dist} km) from {prev_place.name}"


def _filter_venues_for_request(
    venues: List[VerifiedPlace],
    request: DatePlanRequest,
    start_hour: int,
) -> List[VerifiedPlace]:
    veg_only = any("veg" == f.strip().lower() or "vegetarian" in f.lower() for f in request.food_preferences)
    filtered: List[VerifiedPlace] = []
    for v in venues:
        # Check rough opening hours compatibility
        if v.close_hour <= start_hour:
            continue
        if v.category == "dinner" and veg_only and "veg" not in v.tags and v.source == "demo_curated":
            continue
        # Single stop shouldn't exceed total budget
        if v.estimated_cost_for_two_inr > request.budget_inr:
            continue
        filtered.append(v)
    return filtered or venues


def _pick_demo_stops(
    candidates: List[VerifiedPlace],
    request: DatePlanRequest,
    start_hour: int,
) -> List[VerifiedPlace]:
    """Select 3 cohesive stops (cafe -> activity/walk -> dinner/dessert) within combined budget."""
    budget = request.budget_inr
    mod_notes = (request.modification_notes or "").lower()
    want_tokens = {
        t.lower().strip()
        for t in request.preferred_activities + request.food_preferences + [request.atmosphere]
        if t.strip()
    }

    def score_place(p: VerifiedPlace) -> float:
        s = 0.0
        for tag in p.tags:
            if any(w in tag or tag in w for w in want_tokens):
                s += 3.0
        if mod_notes:
            if any(word in p.neighborhood.lower() or word in p.name.lower() or word in " ".join(p.tags) for word in mod_notes.split() if len(word) > 3):
                s += 5.0
        return s

    cafes = sorted([p for p in candidates if p.category == "cafe"], key=score_place, reverse=True)
    activities = sorted([p for p in candidates if p.category in ("activity", "walk")], key=score_place, reverse=True)
    dinners = sorted([p for p in candidates if p.category in ("dinner", "dessert")], key=score_place, reverse=True)

    # Try combinations that fit within budget
    for cafe in (cafes[:4] or candidates[:2]):
        for act in (activities[:5] or candidates[:2]):
            if act.venue_id == cafe.venue_id:
                continue
            for dinner in (dinners[:5] or candidates[:3]):
                if dinner.venue_id in (cafe.venue_id, act.venue_id):
                    continue
                total = cafe.estimated_cost_for_two_inr + act.estimated_cost_for_two_inr + dinner.estimated_cost_for_two_inr
                if total <= budget:
                    return [cafe, act, dinner]

    # Tight budget fallback: pick cheapest cafe + free/low-cost walk + affordable dinner/dessert
    cheapest_cafe = min(cafes, key=lambda x: x.estimated_cost_for_two_inr, default=candidates[0])
    cheapest_act = min(
        [a for a in activities if a.venue_id != cheapest_cafe.venue_id] or candidates,
        key=lambda x: x.estimated_cost_for_two_inr,
    )
    cheapest_dinner = min(
        [d for d in dinners if d.venue_id not in (cheapest_cafe.venue_id, cheapest_act.venue_id)] or candidates,
        key=lambda x: x.estimated_cost_for_two_inr,
    )
    chosen = [cheapest_cafe, cheapest_act]
    if cheapest_cafe.estimated_cost_for_two_inr + cheapest_act.estimated_cost_for_two_inr + cheapest_dinner.estimated_cost_for_two_inr <= budget:
        chosen.append(cheapest_dinner)
    elif len(chosen) < 2 and len(candidates) >= 2:
        chosen.append(candidates[1])
    return chosen


def _ground_and_validate_itinerary(
    raw_stops: List[dict],
    title: str,
    summary: str,
    verified_map: Dict[str, VerifiedPlace],
    data_source: str,
    planner_mode: str,
    hub_info: dict,
    budget_inr: int,
) -> DateItinerary:
    """
    Anti-hallucination grounding step: every stop MUST map to a verified venue_id.
    Name, address, neighborhood, maps_url, and opening_hours are overwritten from the verified record
    so an LLM can never fabricate venues, addresses, or hours.
    """
    grounded_stops: List[ItineraryStop] = []
    prev_place: Optional[VerifiedPlace] = None
    seen_ids: set[str] = set()

    for idx, item in enumerate(raw_stops, start=1):
        vid = str(item.get("venue_id", ""))
        place = verified_map.get(vid)
        if not place or vid in seen_ids:
            continue
        seen_ids.add(vid)
        travel_str = _travel_between(prev_place, place)
        grounded_stops.append(
            ItineraryStop(
                order=len(grounded_stops) + 1,
                time_slot=str(item.get("time_slot") or _format_hour(18 + idx - 1)),
                category=place.category,
                venue_id=place.venue_id,
                venue_name=place.name,
                address=place.address,
                neighborhood=place.neighborhood,
                maps_url=place.maps_url,
                opening_hours=place.opening_hours,
                estimated_cost_inr=place.estimated_cost_for_two_inr,
                travel_from_previous=travel_str,
                why_recommended=str(
                    item.get("why_recommended")
                    or f"Fits your {place.category} preference in {place.neighborhood} within budget."
                ),
                verified_source=place.source,
                photo_url=place.photo_url,
            )
        )
        prev_place = place

    if len(grounded_stops) < 2:
        raise ValueError("LLM returned fewer than 2 grounded verified venues.")

    total_cost = sum(stop.estimated_cost_inr for stop in grounded_stops)
    is_demo = data_source == "demo_curated" or planner_mode == "demo_rule_based"
    demo_parts = []
    if data_source == "demo_curated":
        demo_parts.append("curated Chennai demo venue catalog (no live Google Places key configured)")
    if planner_mode == "demo_rule_based":
        demo_parts.append("deterministic Demo Mode itinerary composer (no live LLM API key configured)")

    demo_notice = (
        f"Demo Mode active: built using {' and '.join(demo_parts)}. "
        "All venues are real Chennai spots from our curated catalog; please verify live hours on Maps."
        if is_demo
        else None
    )

    return DateItinerary(
        title=title,
        summary=summary,
        data_source=data_source,  # type: ignore[arg-type]
        planner_mode=planner_mode,  # type: ignore[arg-type]
        is_demo_mode=is_demo,
        demo_notice=demo_notice,
        meeting_area=hub_info["hub_label"],
        person_a_travel=hub_info["person_a_travel"],
        person_b_travel=hub_info["person_b_travel"],
        total_estimated_cost_inr=total_cost,
        within_budget=total_cost <= budget_inr,
        stops=grounded_stops,
    )


async def _call_gemini_planner(
    api_key: str,
    model: str,
    request: DatePlanRequest,
    hub_info: dict,
    candidates: List[VerifiedPlace],
    conversation_context: Optional[dict] = None,
) -> dict:
    venue_catalog = [
        {
            "venue_id": v.venue_id,
            "name": v.name,
            "neighborhood": v.neighborhood,
            "category": v.category,
            "estimated_cost_for_two_inr": v.estimated_cost_for_two_inr,
            "opening_hours": v.opening_hours,
            "tags": list(v.tags),
        }
        for v in candidates[:18]
    ]
    ctx_block = ""
    if conversation_context:
        ctx_block = f"Match & conversation context:\n{json.dumps(conversation_context, ensure_ascii=False)}\n"

    prompt = (
        f"You are OFFLINE's warm, thoughtful local-guide date planner for {hub_info['hub_label']}. "
        "Select 3 complementary verified venues from the JSON list below (typically a café/opener, "
        "an activity or stroll, and a dinner/dessert stop) that fit within the combined budget and "
        "reflect both people's interests, conversation topics, dietary notes, and vibe.\n"
        f"{ctx_block}"
        f"Date parameters: date={request.preferred_date}, time={request.time_range}, "
        f"meeting_area={hub_info['hub_label']}, budget_inr={request.budget_inr}, "
        f"activities={request.preferred_activities}, food={request.food_preferences}, "
        f"atmosphere={request.atmosphere}, travel={request.travel_preference}, "
        f"custom_request={request.modification_notes or 'None'}.\n"
        "STRICT RULES:\n"
        "1. Use ONLY exact venue_id strings from Verified venues.\n"
        "2. Keep combined estimated_cost_for_two_inr <= budget_inr when possible.\n"
        "3. Write warm, personal 'why_recommended' notes explaining why this spot fits them.\n"
        "4. Never fabricate venues, prices, addresses, or bookings.\n"
        f"Verified venues:\n{json.dumps(venue_catalog)}"
    )

    response_schema = {
        "type": "OBJECT",
        "properties": {
            "title": {"type": "STRING"},
            "summary": {"type": "STRING"},
            "stops": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "venue_id": {"type": "STRING"},
                        "time_slot": {"type": "STRING"},
                        "why_recommended": {"type": "STRING"},
                    },
                    "required": ["venue_id", "time_slot", "why_recommended"],
                },
            },
        },
        "required": ["title", "summary", "stops"],
    }

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": response_schema,
            "temperature": 0.5,
            "maxOutputTokens": 1400,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    async with httpx.AsyncClient(timeout=35.0) as client:
        resp = await client.post(url, json=payload)
        if resp.status_code >= 400:
            err_msg = resp.text[:300]
            try:
                err_msg = resp.json().get("error", {}).get("message", err_msg)
            except Exception:
                pass
            raise RuntimeError(f"Gemini API error ({resp.status_code}): {err_msg}")
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)


async def _call_openai_planner(
    api_key: str,
    model: str,
    request: DatePlanRequest,
    hub_info: dict,
    candidates: List[VerifiedPlace],
) -> dict:
    venue_catalog = [
        {
            "venue_id": v.venue_id,
            "name": v.name,
            "neighborhood": v.neighborhood,
            "category": v.category,
            "estimated_cost_for_two_inr": v.estimated_cost_for_two_inr,
            "opening_hours": v.opening_hours,
            "tags": list(v.tags),
        }
        for v in candidates[:12]
    ]
    prompt = (
        f"You are OFFLINE's local date planner for {hub_info['hub_label']}. Select 3 verified venues from the JSON list below "
        "to build a cohesive date itinerary within budget. Return ONLY JSON with keys title, summary, stops "
        "(each stop has venue_id, time_slot, why_recommended). Use ONLY provided venue_id values.\n"
        f"Request: {request.model_dump_json()}\nMidpoint: {hub_info['hub_label']}\n"
        f"Verified venues: {json.dumps(venue_catalog)}"
    )
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    body = {
        "model": model,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "Return structured JSON only. Never invent venues."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
    }
    async with httpx.AsyncClient(timeout=25.0) as client:
        resp = await client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=body)
        resp.raise_for_status()
        data = resp.json()
        return json.loads(data["choices"][0]["message"]["content"])


async def generate_date_itinerary(
    request: DatePlanRequest,
    conversation_context: Optional[dict] = None,
) -> DateItinerary:
    settings = get_settings()
    hub_info = await compute_midpoint_hub_async(request.person_a_area, request.person_b_area)
    places, data_source = await search_verified_places(
        hub_lat=hub_info["hub_lat"],
        hub_lng=hub_info["hub_lng"],
        hub_label=hub_info["hub_label"],
        activities=request.preferred_activities,
        food_preferences=request.food_preferences,
    )

    start_hour = _parse_start_hour(request.time_range)
    candidates = _filter_venues_for_request(places, request, start_hour)
    verified_map = {v.venue_id: v for v in places}

    effective_gemini_key = settings.GEMINI_API_KEY.strip()
    if effective_gemini_key:
        try:
            raw = await _call_gemini_planner(
                effective_gemini_key,
                settings.GEMINI_MODEL,
                request,
                hub_info,
                candidates,
                conversation_context=conversation_context,
            )
            return _ground_and_validate_itinerary(
                raw_stops=raw.get("stops", []),
                title=raw.get("title") or f"An Evening in {hub_info['hub_label']}",
                summary=raw.get("summary") or f"Curated {request.atmosphere} plan near {hub_info['hub_label']}.",
                verified_map=verified_map,
                data_source=data_source,
                planner_mode="gemini",
                hub_info=hub_info,
                budget_inr=request.budget_inr,
            )
        except Exception:
            pass

    if settings.active_llm_provider == "openai" and settings.OPENAI_API_KEY:
        try:
            raw = await _call_openai_planner(
                settings.OPENAI_API_KEY, settings.OPENAI_MODEL, request, hub_info, candidates
            )
            return _ground_and_validate_itinerary(
                raw_stops=raw.get("stops", []),
                title=raw.get("title") or f"An Evening in {hub_info['hub_label']}",
                summary=raw.get("summary") or f"Curated {request.atmosphere} plan near {hub_info['hub_label']}.",
                verified_map=verified_map,
                data_source=data_source,
                planner_mode="openai",
                hub_info=hub_info,
                budget_inr=request.budget_inr,
            )
        except Exception:
            pass

    # Deterministic grounded planner (Demo Mode)
    selected = _pick_demo_stops(candidates, request, start_hour)
    raw_stops = []
    for idx, place in enumerate(selected):
        slot_hour = min(21, start_hour + idx)
        if place.category == "cafe":
            reason = f"Great relaxed opener in {place.neighborhood} to grab coffee and ease into conversation."
        elif place.category in ("activity", "walk"):
            reason = f"Low-pressure shared experience matching your {request.atmosphere} vibe."
        else:
            reason = f"Thoughtful dinner/dessert spot keeping your combined spend comfortably around ₹{request.budget_inr}."
        raw_stops.append(
            {
                "venue_id": place.venue_id,
                "time_slot": _format_hour(slot_hour),
                "why_recommended": reason,
            }
        )

    title = f"{request.preferred_date}: Slow Evening around {hub_info['hub_label'].split(',')[0]}"
    summary = (
        f"Balanced midpoint near {hub_info['hub_label']} for {request.person_a_area} & "
        f"{request.person_b_area} — tailored for a {request.atmosphere} outing within ₹{request.budget_inr}."
    )
    return _ground_and_validate_itinerary(
        raw_stops=raw_stops,
        title=title,
        summary=summary,
        verified_map=verified_map,
        data_source=data_source,
        planner_mode="demo_rule_based",
        hub_info=hub_info,
        budget_inr=request.budget_inr,
    )
