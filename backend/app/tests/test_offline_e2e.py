from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from io import BytesIO

from PIL import Image
from fastapi.testclient import TestClient


def _register_and_onboard(
    client: TestClient,
    email: str,
    name: str,
    gender: str = "man",
    interested_in: str = "everyone",
    dob: str = "2001-05-15",
    location: str = "Velachery, Chennai",
    age_min: int = 20,
    age_max: int = 32,
):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "display_name": name,
            "date_of_birth": dob,
            "gender": gender,
            "accepted_terms": True,
            "accepted_privacy": True,
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    user_id = reg.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {token}"}

    prof = client.put(
        "/api/profiles/me",
        headers=headers,
        json={
            "display_name": name,
            "bio": f"Hi, I am {name} exploring Chennai offline over coffee and walks.",
            "gender": gender,
            "interested_in": interested_in,
            "location": location,
            "location_sharing_consent": True,
            "relationship_intention": "serious_relationship",
            "occupation_or_college": "Chennai Tech",
            "preferred_age_min": age_min,
            "preferred_age_max": age_max,
            "preferred_max_distance_km": 40,
            "interest_names": ["Specialty Coffee", "Indie Cinema", "Badminton"],
            "prompts": [
                {
                    "question": "I could talk about movies for hours.",
                    "answer": "Give me your sharpest opinion on 90s Tamil cinema.",
                    "display_order": 0,
                }
            ],
            "onboarding_completed": True,
        },
    )
    assert prof.status_code == 200, prof.text
    return {"id": user_id, "email": email, "token": token, "headers": headers, "profile": prof.json()}


def test_01_registration_age_18_plus_and_login(client: TestClient):
    # Underage registration must be rejected
    underage = client.post(
        "/api/auth/register",
        json={
            "email": "minor@offline.in",
            "password": "StrongPassword123!",
            "display_name": "Young User",
            "date_of_birth": "2012-01-01",
            "gender": "man",
            "accepted_terms": True,
            "accepted_privacy": True,
        },
    )
    assert underage.status_code == 422

    # Adult registration & login succeed
    u = _register_and_onboard(client, "alice@offline.in", "Alice", gender="woman")
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "alice@offline.in", "password": "StrongPassword123!"},
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["user"]["id"] == u["id"]


def test_02_profile_photo_upload_and_privacy_no_exact_coords(client: TestClient):
    u = _register_and_onboard(client, "photo@offline.in", "Priya", gender="woman")

    # Create valid image in memory with Pillow
    buf = BytesIO()
    Image.new("RGB", (300, 300), (200, 100, 80)).save(buf, format="JPEG")
    buf.seek(0)

    up = client.post(
        "/api/profiles/me/photos",
        headers=u["headers"],
        files={"file": ("portrait.jpg", buf.getvalue(), "image/jpeg")},
        data={"caption": "Afternoon filter kaapi"},
    )
    assert up.status_code == 201, up.text
    assert up.json()["url"].startswith("/api/media/uploads/")

    # Verify public profile never exposes email or raw coordinates
    viewer = _register_and_onboard(client, "viewer@offline.in", "Karthik", gender="man")
    pub = client.get(f"/api/profiles/{u['id']}", headers=viewer["headers"])
    assert pub.status_code == 200
    body = pub.json()
    assert "email" not in body
    assert "approximate_latitude" not in body
    assert "approximate_longitude" not in body


def test_03_04_comment_based_likes_and_mutual_matching(client: TestClient):
    aarav = _register_and_onboard(client, "aarav@offline.in", "Aarav", gender="man")
    meera = _register_and_onboard(client, "meera@offline.in", "Meera", gender="woman", location="Anna Nagar, Chennai")

    # Discovery feed surfaces Meera to Aarav
    feed = client.get("/api/discovery", headers=aarav["headers"])
    assert feed.status_code == 200
    assert any(p["user_id"] == meera["id"] for p in feed.json())

    # Empty or trivial comment-less like must be rejected (no meaningless swipe-right!)
    blank_like = client.post(
        "/api/likes",
        headers=aarav["headers"],
        json={"receiver_id": meera["id"], "target_type": "prompt", "comment": "   "},
    )
    assert blank_like.status_code == 422

    # Contextual comment like succeeds
    prompt_id = meera["profile"]["prompts"][0]["id"]
    sent_like = client.post(
        "/api/likes",
        headers=aarav["headers"],
        json={
            "receiver_id": meera["id"],
            "target_type": "prompt",
            "target_id": prompt_id,
            "comment": "Wait, 90s Mani Ratnam cinematography is unmatched — let's debate!",
        },
    )
    assert sent_like.status_code == 201

    # Meera views incoming interest and accepts -> creates match + conversation
    incoming = client.get("/api/likes/incoming", headers=meera["headers"])
    assert incoming.status_code == 200
    assert len(incoming.json()) == 1
    like_id = incoming.json()[0]["like"]["id"]

    resp = client.post(
        f"/api/likes/{like_id}/respond",
        headers=meera["headers"],
        json={"decision": "accepted", "start_conversation": True},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["match"] is not None
    assert data["conversation"] is not None


def _create_match_only(client: TestClient, sender, receiver, comment: str) -> str:
    like_resp = client.post(
        "/api/likes",
        headers=sender["headers"],
        json={"receiver_id": receiver["id"], "target_type": "profile", "comment": comment},
    )
    assert like_resp.status_code == 201, like_resp.text
    like_id = like_resp.json()["id"]
    acc = client.post(
        f"/api/likes/{like_id}/respond",
        headers=receiver["headers"],
        json={"decision": "accepted", "start_conversation": False},
    )
    assert acc.status_code == 200, acc.text
    return acc.json()["match"]["id"]


def test_05_06_07_08_three_conversation_cap_concurrency_pause_and_release(client: TestClient):
    hub = _register_and_onboard(client, "hub@offline.in", "HubUser", gender="man")
    partners = [
        _register_and_onboard(client, f"p{i}@offline.in", f"Partner{i}", gender="woman")
        for i in range(1, 6)
    ]
    match_ids = [
        _create_match_only(client, partners[i], hub, f"Loved prompt number {i + 1}!")
        for i in range(5)
    ]

    # Activate 2 conversations normally
    c1 = client.post("/api/conversations", headers=hub["headers"], json={"match_id": match_ids[0]})
    c2 = client.post("/api/conversations", headers=hub["headers"], json={"match_id": match_ids[1]})
    assert c1.status_code == 201
    assert c2.status_code == 201
    conv1_id = c1.json()["id"]
    conv2_id = c2.json()["id"]

    # Pause conv1 -> paused conversations MUST continue to occupy a slot!
    paused = client.post(f"/api/conversations/{conv1_id}/pause", headers=hub["headers"])
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"

    slots = client.get("/api/conversations/slots", headers=hub["headers"]).json()
    assert slots["occupied_slots"] == 2
    assert slots["active_count"] == 1
    assert slots["paused_count"] == 1

    # Concurrent activation race test: fire 3 simultaneous activations when 1 slot remains!
    def _activate(mid: str):
        return client.post("/api/conversations", headers=hub["headers"], json={"match_id": mid})

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(_activate, match_ids[2:5]))

    successes = [r for r in results if r.status_code == 201]
    conflicts = [r for r in results if r.status_code == 409]
    assert len(successes) == 1, f"Expected strictly 1 winner, got {[r.status_code for r in results]}"
    assert len(conflicts) == 2
    assert "already talking to 3" in conflicts[0].json()["detail"] or "Conversation limit reached" in conflicts[0].json()["detail"]

    # Slot count must never exceed 3
    slots_full = client.get("/api/conversations/slots", headers=hub["headers"]).json()
    assert slots_full["occupied_slots"] == 3
    assert slots_full["is_full"] is True

    # Mutual close on conv2: Partner2 requests close, HubUser confirms -> releases slot!
    req_close = client.post(f"/api/conversations/{conv2_id}/close", headers=partners[1]["headers"], json={"force_unmatch": False})
    assert req_close.status_code == 200
    assert req_close.json()["status"] == "active"  # awaiting confirmation
    assert req_close.json()["close_requested_by"] == partners[1]["id"]

    confirm_close = client.post(f"/api/conversations/{conv2_id}/close", headers=hub["headers"], json={"force_unmatch": False})
    assert confirm_close.status_code == 200
    assert confirm_close.json()["status"] == "closed"

    slots_after = client.get("/api/conversations/slots", headers=hub["headers"]).json()
    assert slots_after["occupied_slots"] == 2
    assert slots_after["remaining_slots"] == 1

    # Now the previously blocked 4th match can activate!
    retry = client.post("/api/conversations", headers=hub["headers"], json={"match_id": match_ids[4]})
    assert retry.status_code == 201


def test_09_message_access_permissions_and_unmatched_block(client: TestClient):
    u1 = _register_and_onboard(client, "u1@offline.in", "U1", gender="man")
    u2 = _register_and_onboard(client, "u2@offline.in", "U2", gender="woman")
    intruder = _register_and_onboard(client, "intruder@offline.in", "Intruder", gender="man")

    mid = _create_match_only(client, u1, u2, "Thoughtful opening comment on books.")
    conv = client.post("/api/conversations", headers=u1["headers"], json={"match_id": mid}).json()
    conv_id = conv["id"]

    # Intruder cannot read or send messages
    assert client.get(f"/api/conversations/{conv_id}/messages", headers=intruder["headers"]).status_code == 403
    assert (
        client.post(
            f"/api/conversations/{conv_id}/messages",
            headers=intruder["headers"],
            json={"content": "Unsolicited DM"},
        ).status_code
        == 403
    )

    # Participants can message and read receipts update
    m_send = client.post(
        f"/api/conversations/{conv_id}/messages",
        headers=u1["headers"],
        json={"content": "Hey! Free for coffee Saturday?"},
    )
    assert m_send.status_code == 201
    assert m_send.json()["read_at"] is None

    m_list = client.get(f"/api/conversations/{conv_id}/messages", headers=u2["headers"])
    assert m_list.status_code == 200
    assert any(m["content"] == "Hey! Free for coffee Saturday?" and m["read_at"] is not None for m in m_list.json())


def test_10_11_12_date_plan_generation_validation_and_mutual_approval(client: TestClient):
    aarav = _register_and_onboard(client, "dp1@offline.in", "Aarav", gender="man", location="Velachery, Chennai")
    meera = _register_and_onboard(client, "dp2@offline.in", "Meera", gender="woman", location="Anna Nagar, Chennai")

    mid = _create_match_only(client, aarav, meera, "Would love to visit an art gallery together.")
    conv_id = client.post("/api/conversations", headers=aarav["headers"], json={"match_id": mid}).json()["id"]

    gen = client.post(
        "/api/date-plans/generate",
        headers=aarav["headers"],
        json={
            "conversation_id": conv_id,
            "preferred_date": "Saturday evening",
            "time_range": "6:00 PM - 9:30 PM",
            "person_a_area": "Velachery, Chennai",
            "person_b_area": "Anna Nagar, Chennai",
            "budget_inr": 1000,
            "preferred_activities": ["cafes", "books", "walk"],
            "food_preferences": ["veg", "casual dining"],
            "atmosphere": "casual and relaxed",
            "travel_preference": "short auto or metro",
        },
    )
    assert gen.status_code == 201, gen.text
    plan = gen.json()
    itinerary = plan["itinerary"]

    assert itinerary["is_demo_mode"] is True
    assert itinerary["data_source"] == "demo_curated"
    assert itinerary["within_budget"] is True
    assert itinerary["total_estimated_cost_inr"] <= 1000
    assert len(itinerary["stops"]) >= 2
    assert all(stop["maps_url"].startswith("https://") for stop in itinerary["stops"])
    assert plan["status"] == "proposed"  # only Aarav approved so far

    # Meera requests changes first -> status becomes revision_requested
    rev = client.post(
        f"/api/date-plans/{plan['id']}/vote",
        headers=meera["headers"],
        json={"decision": "request_changes", "note": "Could we try Besant Nagar instead?"},
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "revision_requested"

    # Regenerate v2 -> Meera approves -> mutual approval achieved!
    gen2 = client.post(
        "/api/date-plans/generate",
        headers=aarav["headers"],
        json={
            "conversation_id": conv_id,
            "preferred_date": "Sunday evening",
            "time_range": "5:00 PM - 8:30 PM",
            "person_a_area": "Adyar, Chennai",
            "person_b_area": "Besant Nagar, Chennai",
            "budget_inr": 1000,
            "preferred_activities": ["beach", "walk", "cafes"],
            "food_preferences": ["south indian", "veg"],
            "atmosphere": "breezy casual",
            "travel_preference": "walkable",
            "modification_notes": "Besant Nagar beachside",
        },
    )
    assert gen2.status_code == 201
    plan2 = gen2.json()
    assert plan2["version"] == 2

    approve = client.post(
        f"/api/date-plans/{plan2['id']}/vote",
        headers=meera["headers"],
        json={"decision": "approved"},
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"
    assert len(approve.json()["votes"]) == 2


def test_13_friends_activity_isolation_and_join_flow(client: TestClient):
    host = _register_and_onboard(client, "host@offline.in", "Rohan", gender="man")
    joiner = _register_and_onboard(client, "joiner@offline.in", "Tara", gender="woman")

    event_time = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    created = client.post(
        "/api/friends/activities",
        headers=host["headers"],
        json={
            "title": "Badminton doubles in Velachery",
            "description": "Two courts booked for 90 mins, intermediate friendly rally.",
            "activity_type": "badminton",
            "location": "Velachery, Chennai",
            "event_time": event_time,
            "max_participants": 2,
            "format_preference": "group",
            "visibility": "public",
        },
    )
    assert created.status_code == 201
    post_id = created.json()["id"]

    # Joiner requests to join
    joined = client.post(
        f"/api/friends/activities/{post_id}/join",
        headers=joiner["headers"],
        json={"intro_note": "Play twice a week, happy to join!"},
    )
    assert joined.status_code == 200
    assert joined.json()["my_participation_status"] == "pending"

    # Host inspects pending participant and accepts -> reaches max_participants=2 so status='full'
    detail = client.get(f"/api/friends/activities/{post_id}", headers=host["headers"]).json()
    part_id = detail["participants"][0]["id"]
    decided = client.post(
        f"/api/friends/activities/{post_id}/participants/{part_id}/decide",
        headers=host["headers"],
        json={"decision": "accepted"},
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == "full"
    assert decided.json()["current_participants_count"] == 2

    # Crucial business rule: Friends activity participation NEVER creates romantic match or consumes dating slots!
    assert client.get("/api/matches", headers=joiner["headers"]).json() == []
    assert client.get("/api/conversations/slots", headers=joiner["headers"]).json()["occupied_slots"] == 0

    # Leaving re-opens the activity
    left = client.post(f"/api/friends/activities/{post_id}/leave", headers=joiner["headers"])
    assert left.status_code == 200
    assert left.json()["status"] == "open"


def test_14_blocking_reporting_and_account_deletion(client: TestClient):
    a = _register_and_onboard(client, "safe1@offline.in", "UserA", gender="man")
    b = _register_and_onboard(client, "safe2@offline.in", "UserB", gender="woman")

    mid = _create_match_only(client, a, b, "Hello from safety test!")
    conv_id = client.post("/api/conversations", headers=a["headers"], json={"match_id": mid}).json()["id"]

    # Report UserB
    rep = client.post(
        "/api/safety/reports",
        headers=a["headers"],
        json={
            "reported_user_id": b["id"],
            "context_type": "conversation",
            "context_id": conv_id,
            "reason": "Harassment",
            "description": "Sent disrespectful messages after being asked to stop.",
        },
    )
    assert rep.status_code == 201

    # Block UserB -> immediately closes conversation & releases slot + hides profile
    blk = client.post(
        "/api/safety/blocks",
        headers=a["headers"],
        json={"blocked_user_id": b["id"]},
    )
    assert blk.status_code == 201
    assert client.get("/api/conversations/slots", headers=a["headers"]).json()["occupied_slots"] == 0
    assert client.get(f"/api/profiles/{b['id']}", headers=a["headers"]).status_code == 404

    # Delete account permanently
    del_resp = client.request(
        "DELETE",
        "/api/auth/account",
        headers=a["headers"],
        json={"confirm_text": "DELETE"},
    )
    assert del_resp.status_code == 200
    assert client.get("/api/auth/me", headers=a["headers"]).status_code == 401


def test_15_seed_accounts_and_evaluator_experience(client: TestClient):
    from app.database.seed import seed_database_if_empty

    seed_database_if_empty()

    login = client.post(
        "/api/auth/login",
        json={"email": "aarav@offline.in", "password": "OfflineDemo2026!"},
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    convs = client.get("/api/conversations", headers=headers).json()
    assert convs["slot_status"]["occupied_slots"] == 2
    assert len(convs["ready_matches"]) >= 1

    incoming = client.get("/api/likes/incoming", headers=headers).json()
    assert len(incoming) >= 2

    plans = client.get("/api/date-plans", headers=headers).json()
    assert len(plans) >= 1

    activities = client.get("/api/friends/activities", headers=headers).json()
    assert len(activities) >= 5


def test_16_gemini_planner_grounding_and_status(client: TestClient, monkeypatch):
    from unittest.mock import AsyncMock
    import app.services.itinerary_service as itin_svc
    from app.core.config import get_settings

    status_resp = client.get("/api/date-plans/status")
    assert status_resp.status_code == 200
    assert "gemini_configured" in status_resp.json()

    aarav = _register_and_onboard(client, "gem1@offline.in", "AaravG", gender="man", location="Velachery, Chennai")
    meera = _register_and_onboard(client, "gem2@offline.in", "MeeraG", gender="woman", location="Anna Nagar, Chennai")
    mid = _create_match_only(client, aarav, meera, "Loved your note on indie cinema!")
    conv_id = client.post("/api/conversations", headers=aarav["headers"], json={"match_id": mid}).json()["id"]

    # Send a message so conversation_context includes recent chat snippets
    client.post(
        f"/api/conversations/{conv_id}/messages",
        headers=aarav["headers"],
        json={"content": "Should we grab filter coffee and browse books?"},
    )

    captured_contexts = []

    async def fake_gemini(api_key, model, request, hub_info, candidates, conversation_context=None):
        captured_contexts.append((api_key, conversation_context))
        return {
            "title": "Gemini Curated Evening",
            "summary": "Custom itinerary shaped around filter coffee and books.",
            "stops": [
                {
                    "venue_id": "chn_writers_cafe",
                    "time_slot": "6:00 PM",
                    "why_recommended": "Matches your chat about browsing books over coffee.",
                },
                {
                    "venue_id": "chn_semmozhi",
                    "time_slot": "7:15 PM",
                    "why_recommended": "Calm garden walk close by.",
                },
            ],
        }

    settings = get_settings()
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "AIza-server-test-key")
    monkeypatch.setattr(itin_svc, "get_settings", lambda: settings)
    monkeypatch.setattr(itin_svc, "_call_gemini_planner", AsyncMock(side_effect=fake_gemini))

    gen = client.post(
        "/api/date-plans/generate",
        headers=aarav["headers"],
        json={
            "conversation_id": conv_id,
            "preferred_date": "Saturday Evening",
            "time_range": "6:00 PM - 9:00 PM",
            "person_a_area": "Velachery, Chennai",
            "person_b_area": "Anna Nagar, Chennai",
            "budget_inr": 1000,
            "preferred_activities": ["cafes", "books"],
            "food_preferences": ["veg"],
            "atmosphere": "casual and relaxed",
            "travel_preference": "metro or short auto",
        },
    )
    assert gen.status_code == 201, gen.text
    plan = gen.json()
    assert plan["itinerary"]["planner_mode"] == "gemini"
    assert plan["itinerary"]["stops"][0]["venue_name"] == "Writer's Café"
    assert captured_contexts[0][0] == "AIza-server-test-key"
    assert "filter coffee" in captured_contexts[0][1]["recent_chat_snippets"][0]


def test_17_hinge_fields_daily_note_quota_and_weighted_discovery(client: TestClient):
    viewer = _register_and_onboard(client, "qviewer@offline.in", "Viewer", gender="man", location="Indiranagar, Bengaluru")
    upd = client.put(
        "/api/profiles/me",
        headers=viewer["headers"],
        json={
            "display_name": "Viewer",
            "bio": "Curious reader and runner exploring new cities offline.",
            "gender": "man",
            "pronouns": "he/him",
            "interested_in": "women",
            "location": "Indiranagar, Bengaluru",
            "hometown": "Kochi",
            "height_cm": 178,
            "education_level": "B.Tech",
            "languages": "English, Malayalam",
            "drinking": "Socially",
            "smoking": "No",
            "exercise": "Daily",
            "pets": "Dog person",
            "family_plans": "Open to kids",
            "location_sharing_consent": True,
            "relationship_intention": "serious_relationship",
            "occupation_or_college": "Product Engineer",
            "preferred_age_min": 20,
            "preferred_age_max": 32,
            "preferred_max_distance_km": 100,
            "interest_names": ["Specialty Coffee", "Indie Cinema", "Badminton"],
            "prompts": [{"question": "My ideal Sunday morning looks like...", "answer": "Coffee and a quiet run.", "display_order": 0}],
            "onboarding_completed": True,
        },
    )
    assert upd.status_code == 200, upd.text
    assert upd.json()["height_cm"] == 178
    assert upd.json()["hometown"] == "Kochi"

    # Candidate with aligned interests + open slot
    c1 = _register_and_onboard(client, "cand1@offline.in", "CandidateOne", gender="woman", interested_in="men", location="Koramangala, Bengaluru")
    feed = client.get("/api/discovery", headers=viewer["headers"]).json()
    assert any(p["user_id"] == c1["id"] and len(p["compatibility_reasons"]) >= 1 for p in feed)

    # Create 8 candidates and exhaust daily note quota (default 8/day)
    quota0 = client.get("/api/likes/quota", headers=viewer["headers"]).json()
    assert quota0["daily_limit"] == 8
    assert quota0["remaining_today"] == 8

    targets = [
        _register_and_onboard(client, f"qt{i}@offline.in", f"Target{i}", gender="woman", interested_in="men")
        for i in range(9)
    ]
    for i in range(8):
        r = client.post(
            "/api/likes",
            headers=viewer["headers"],
            json={"receiver_id": targets[i]["id"], "target_type": "profile", "comment": f"Thoughtful note #{i+1} on your story!"},
        )
        assert r.status_code == 201, r.text

    quota_empty = client.get("/api/likes/quota", headers=viewer["headers"]).json()
    assert quota_empty["remaining_today"] == 0

    blocked_9th = client.post(
        "/api/likes",
        headers=viewer["headers"],
        json={"receiver_id": targets[8]["id"], "target_type": "profile", "comment": "Ninth thoughtful note today!"},
    )
    assert blocked_9th.status_code == 429


def test_18_ai_wavelength_interview_and_weekly_match_cooldown(client: TestClient):
    u = _register_and_onboard(client, "wave1@offline.in", "Riya", gender="woman", interested_in="men", location="Indiranagar, Bengaluru")
    cand = _register_and_onboard(client, "wave2@offline.in", "Kabir", gender="man", interested_in="women", location="Koramangala, Bengaluru")

    dash0 = client.get("/api/ai-match", headers=u["headers"]).json()
    assert dash0["interview"] is None
    assert dash0["is_eligible_for_free_match"] is True

    started = client.post("/api/ai-match/interview/start", headers=u["headers"])
    assert started.status_code == 200
    assert started.json()["status"] == "in_progress"
    assert len(started.json()["transcript"]) == 1

    r1 = client.post(
        "/api/ai-match/interview/reply",
        headers=u["headers"],
        json={"message": "I recharge over quiet Sunday morning coffee, independent bookstores, and long walks without rushing."},
    )
    assert r1.status_code == 200
    assert r1.json()["turn_count"] == 1

    completed = client.post("/api/ai-match/interview/complete", headers=u["headers"])
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"
    assert len(completed.json()["summary_narrative"]) > 15

    # Generate 1 free weekly wavelength match
    w1 = client.post("/api/ai-match/generate-weekly", headers=u["headers"])
    assert w1.status_code == 200, w1.text
    w_data = w1.json()
    assert w_data["matched_user"]["user_id"] == cand["id"]
    assert len(w_data["reasons"]) >= 3
    assert w_data["compatibility_score"] > 0

    # Immediate second request in same week is blocked by 7-day cooldown
    w2 = client.post("/api/ai-match/generate-weekly", headers=u["headers"])
    assert w2.status_code == 409

    dash1 = client.get("/api/ai-match", headers=u["headers"]).json()
    assert dash1["is_eligible_for_free_match"] is False
    assert dash1["days_remaining"] >= 1


