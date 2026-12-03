from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List

from PIL import Image, ImageDraw
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.connection import Base, SessionLocal, engine
from app.database.models import (
    AIInterview,
    ActivityParticipant,
    ActivityPost,
    Conversation,
    DatePlan,
    DatePlanVote,
    Interest,
    Like,
    Match,
    Message,
    Profile,
    ProfilePhoto,
    ProfilePrompt,
    User,
)
from app.services.places_service import CURATED_CHENNAI_VENUES

CURATED_INTERESTS = [
    ("Specialty Coffee", "food"),
    ("Filter Kaapi", "food"),
    ("Indie Cinema", "books_film"),
    ("Badminton", "sports"),
    ("Trekking", "outdoors"),
    ("Board Games", "games"),
    ("Photography", "arts"),
    ("Beach Walks", "outdoors"),
    ("Bookstores", "books_film"),
    ("Live Music", "music"),
    ("Cycling", "sports"),
    ("Art Galleries", "arts"),
    ("South Indian Food", "food"),
    ("Baking & Pastry", "food"),
    ("Surfing", "sports"),
    ("Pottery & Crafts", "arts"),
    ("Running", "sports"),
    ("Stand-up Comedy", "arts"),
]


def _ensure_fallback_portrait(path: Path, accent_rgb: tuple[int, int, int], bg_rgb: tuple[int, int, int], initials: str) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (720, 900), bg_rgb)
    draw = ImageDraw.Draw(img)

    # Warm editorial layered poster aesthetic (sunset arch, horizon, subtle portrait silhouette)
    r, g, b = accent_rgb
    soft_tint = (min(255, r + 40), min(255, g + 45), min(255, b + 40))
    deep_ink = (36, 31, 28)

    # Subtle background frame
    draw.rectangle((28, 28, 692, 872), outline=(225, 214, 198), width=3)
    # Warm sun/arch backdrop
    draw.rounded_rectangle((70, 80, 650, 760), radius=290, fill=soft_tint)
    draw.ellipse((150, 140, 570, 560), fill=accent_rgb)
    # Stylized minimalist editorial portrait silhouette
    draw.ellipse((268, 240, 452, 424), fill=(250, 246, 239))
    draw.pieslice((168, 442, 552, 840), start=180, end=360, fill=(250, 246, 239))
    # Subtle Chennai coastal wave line near base
    draw.rectangle((70, 700, 650, 760), fill=bg_rgb)
    draw.line([(95, 720), (625, 720)], fill=deep_ink, width=2)
    img.save(path, format="JPEG", quality=90)


def ensure_seed_interests(db: Session) -> Dict[str, Interest]:
    existing = {i.name: i for i in db.execute(select(Interest)).scalars().all()}
    for name, category in CURATED_INTERESTS:
        if name not in existing:
            obj = Interest(name=name, category=category)
            db.add(obj)
            db.flush()
            existing[name] = obj
    return existing


def seed_database_if_empty() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user_count = db.execute(select(func.count(User.id))).scalar_one()
        if user_count and int(user_count) > 0:
            return
        run_seed(db)
    finally:
        db.close()


def run_seed(db: Session) -> None:
    settings = get_settings()
    interests_map = ensure_seed_interests(db)
    now = datetime.now(timezone.utc)
    demo_hash = hash_password("OfflineDemo2026!")

    seed_users_spec = [
        {
            "key": "aarav",
            "email": "aarav@offline.in",
            "display_name": "Aarav Krishnan",
            "dob": date(2001, 4, 14),
            "gender": "man",
            "interested_in": "women",
            "location": "Velachery, Chennai",
            "lat": 12.98,
            "lng": 80.22,
            "intention": "serious_relationship",
            "occupation": "Product Engineer • Guindy",
            "bio": "Building fintech tools by weekday, chasing filter kaapi and quiet bookstores in Mylapore on weekends. Always down for a competitive badminton rally.",
            "interests": ["Specialty Coffee", "Indie Cinema", "Badminton", "Trekking", "Board Games", "Filter Kaapi"],
            "prompts": [
                ("I could talk about movies for hours.", "Mostly Tamil indie cinema, Mani Ratnam framing, and why interval blocks are peak storytelling."),
                ("My ideal Sunday morning looks like...", "7 AM badminton at Velachery, hot pongal after, and browsing Higginbothams without checking Slack."),
            ],
            "photos": [
                ("aarav_1.jpg", "Golden hour at Besant Nagar promenade", (200, 90, 63), (242, 233, 222)),
                ("aarav_2.jpg", "Morning trek near Nagala Hills", (79, 111, 82), (235, 232, 224)),
            ],
        },
        {
            "key": "meera",
            "email": "meera@offline.in",
            "display_name": "Meera Sundaram",
            "dob": date(2002, 8, 22),
            "gender": "woman",
            "interested_in": "men",
            "location": "Anna Nagar, Chennai",
            "lat": 13.09,
            "lng": 80.21,
            "intention": "serious_relationship",
            "occupation": "UX Researcher & Violinist",
            "bio": "Design researcher who still carries a film camera everywhere. Looking for someone kind, curious, and happy to spend two unhurried hours at a quiet café.",
            "interests": ["Photography", "Live Music", "Specialty Coffee", "Bookstores", "Art Galleries", "Filter Kaapi"],
            "prompts": [
                ("A Chennai spot I keep coming back to...", "Amethyst courtyard after a sudden November drizzle — unbeatable iced pour-over."),
                ("The quickest way to win me over is...", "Sending a thoughtful note about something you noticed instead of a generic 'hey'."),
            ],
            "photos": [
                ("meera_1.jpg", "Afternoon light at Anna Nagar Tower Park", (185, 86, 62), (244, 235, 225)),
                ("meera_2.jpg", "Film roll from Mylapore morning walk", (132, 114, 94), (237, 230, 220)),
            ],
        },
        {
            "key": "ananya",
            "email": "ananya@offline.in",
            "display_name": "Ananya Iyer",
            "dob": date(2000, 11, 3),
            "gender": "woman",
            "interested_in": "men",
            "location": "Besant Nagar, Chennai",
            "lat": 13.00,
            "lng": 80.27,
            "intention": "meaningful_dating",
            "occupation": "Marine Conservation Analyst",
            "bio": "Coastal ecologist spending mornings along Bessy and evenings baking sourdough or cycling down ECR. Big believer in meeting in person sooner than later.",
            "interests": ["Cycling", "Beach Walks", "Baking & Pastry", "Trekking", "Photography"],
            "prompts": [
                ("What I am looking forward to doing offline this month...", "Trying a new pottery studio in Alwarpet and catching an early sunrise ride to Mahabs."),
                ("My most controversial South Indian food opinion...", "Ghee podi idli beats masala dosa every single morning of the week."),
            ],
            "photos": [
                ("ananya_1.jpg", "Sunrise ride on East Coast Road", (78, 114, 108), (236, 238, 232)),
                ("ananya_2.jpg", "Calm early morning along Besant Nagar", (78, 114, 108), (236, 238, 232)),
            ],
        },
        {
            "key": "diya",
            "email": "diya@offline.in",
            "display_name": "Diya Venkatesh",
            "dob": date(2002, 2, 19),
            "gender": "woman",
            "interested_in": "men",
            "location": "Adyar, Chennai",
            "lat": 13.00,
            "lng": 80.26,
            "intention": "serious_relationship",
            "occupation": "Urban Architect • Adyar",
            "bio": "Designing breathable spaces in Chennai. Equally obsessed with Art Deco buildings in George Town, indie cinema, and cozy board-game nights.",
            "interests": ["Art Galleries", "Indie Cinema", "Board Games", "Specialty Coffee", "Bookstores"],
            "prompts": [
                ("A book, album, or podcast that changed how I think...", "Invisible Cities by Italo Calvino — changed how I walk through old Chennai neighborhoods."),
                ("My ideal Sunday morning looks like...", "Slow sketch walk around Kapaleeshwarar Tank followed by crisp filter coffee."),
            ],
            "photos": [
                ("diya_1.jpg", "Sketchbook afternoon in Adyar", (196, 108, 72), (245, 236, 224)),
                ("diya_2.jpg", "Madras architectural watercolors on my desk", (196, 108, 72), (245, 236, 224)),
            ],
        },
        {
            "key": "nithya",
            "email": "nithya@offline.in",
            "display_name": "Nithya Balasubramanian",
            "dob": date(2000, 6, 9),
            "gender": "woman",
            "interested_in": "men",
            "location": "Mylapore, Chennai",
            "lat": 13.03,
            "lng": 80.27,
            "intention": "long_term_open",
            "occupation": "Product Designer • Teynampet",
            "bio": "Typography nerd, weekend trekker, and devoted fan of Mylapore street snacks. Let's skip small talk and meet over cold brew or a gallery walk.",
            "interests": ["Trekking", "Art Galleries", "South Indian Food", "Photography", "Running"],
            "prompts": [
                ("Two truths and a gentle exaggeration...", "I've trekked Nagala twice, I collect vintage matchboxes, and I never use Google Maps."),
                ("The quickest way to win me over is...", "Knowing a tucked-away bookstore or bringing sharp wit to a walk."),
            ],
            "photos": [
                ("nithya_1.jpg", "Mylapore courtyard mornings", (166, 92, 68), (242, 233, 223)),
                ("venue_garden_courtyard.jpg", "Favorite quiet courtyard for iced coffee", (166, 92, 68), (242, 233, 223)),
            ],
        },
        {
            "key": "shruti",
            "email": "shruti@offline.in",
            "display_name": "Shruti Natarajan",
            "dob": date(2003, 1, 27),
            "gender": "woman",
            "interested_in": "men",
            "location": "Guindy, Chennai",
            "lat": 13.01,
            "lng": 80.22,
            "intention": "meaningful_dating",
            "occupation": "M.Des Student • IIT Madras",
            "bio": "Grad student prototyping tactile objects and spending too much time on campus cycling loops. Looking for warm, unpretentious company.",
            "interests": ["Pottery & Crafts", "Cycling", "Indie Cinema", "Stand-up Comedy", "Board Games"],
            "prompts": [
                ("What I am looking forward to doing offline this month...", "Finishing my studio thesis and celebrating with an actual board-game marathon."),
                ("I could talk about movies for hours.", "Anything A24, Vetri Maaran, or animated shorts."),
            ],
            "photos": [
                ("shruti_1.jpg", "Ceramic work from the Guindy studio", (125, 102, 82), (243, 236, 227)),
                ("diya_2.jpg", "Morning sketch desk before studio", (125, 102, 82), (243, 236, 227)),
            ],
        },
        {
            "key": "kavya",
            "email": "kavya@offline.in",
            "display_name": "Kavya Ramesh",
            "dob": date(2001, 9, 12),
            "gender": "woman",
            "interested_in": "men",
            "location": "Nungambakkam, Chennai",
            "lat": 13.06,
            "lng": 80.24,
            "intention": "serious_relationship",
            "occupation": "Food Writer & Pastry Chef",
            "bio": "Testing cardamom brioche recipes at dawn and writing neighborhood food essays by afternoon. Looking for someone who loves long dinners and honest conversation.",
            "interests": ["Baking & Pastry", "Specialty Coffee", "South Indian Food", "Bookstores", "Indie Cinema"],
            "prompts": [
                ("My most controversial South Indian food opinion...", "Kumbakonam degree coffee deserves the global fame matcha has."),
                ("A Chennai spot I keep coming back to...", "Writer's Café for an afternoon read with zero rush."),
            ],
            "photos": [
                ("kavya_1.jpg", "Afternoon coffee in Nungambakkam", (192, 96, 65), (247, 238, 228)),
                ("kavya_2.jpg", "Sunday sourdough bake", (158, 122, 92), (242, 236, 228)),
                ("venue_cafe_books.jpg", "My go-to reading corner at Writer's Café", (158, 122, 92), (242, 236, 228)),
            ],
        },
        {
            "key": "tara",
            "email": "tara@offline.in",
            "display_name": "Tara Subramanian",
            "dob": date(2004, 3, 5),
            "gender": "woman",
            "interested_in": "everyone",
            "location": "Alwarpet, Chennai",
            "lat": 13.03,
            "lng": 80.25,
            "intention": "meaningful_dating",
            "occupation": "Literature Postgrad & Editor",
            "bio": "Always halfway through three paperbacks. Hosting small bookstore crawls around Alwarpet and looking for thoughtful one-on-one energy.",
            "interests": ["Bookstores", "Art Galleries", "Filter Kaapi", "Live Music", "Beach Walks"],
            "prompts": [
                ("A book, album, or podcast that changed how I think...", "Tomb of Sand — playful, tender, and completely unexpected."),
                ("My ideal Sunday morning looks like...", "Browsing Odyssey in Adyar then catching sea breeze before noon."),
            ],
            "photos": [
                ("tara_1.jpg", "Lost in a bookstore afternoon", (142, 112, 88), (244, 236, 226)),
                ("tara_2.jpg", "Sunlit reading corner with paperbacks in Alwarpet", (142, 112, 88), (244, 236, 226)),
                ("venue_garden_courtyard.jpg", "Weekend iced coffee break", (142, 112, 88), (244, 236, 226)),
            ],
        },
        {
            "key": "rohan",
            "email": "rohan@offline.in",
            "display_name": "Rohan Deshmukh",
            "dob": date(1999, 7, 18),
            "gender": "man",
            "interested_in": "women",
            "location": "Thiruvanmiyur, Chennai",
            "lat": 12.98,
            "lng": 80.26,
            "intention": "long_term_open",
            "occupation": "Documentary Filmmaker",
            "bio": "Moved to Chennai for ocean mornings and stayed for the indie film scene. Catch me surfing at Covelong or shooting 35mm walks in Mylapore.",
            "interests": ["Surfing", "Photography", "Indie Cinema", "Badminton", "Live Music"],
            "prompts": [
                ("A Chennai spot I keep coming back to...", "Covelong before 6:30 AM when the swell is clean and quiet."),
                ("What I am looking forward to doing offline this month...", "Screening a short documentary and meeting creative folks across the city."),
            ],
            "photos": [
                ("rohan_1.jpg", "Early morning swell near Thiruvanmiyur", (74, 110, 120), (235, 240, 240)),
                ("venue_coastal_beach.jpg", "Bessy sunset after editing all afternoon", (74, 110, 120), (235, 240, 240)),
            ],
        },
        {
            "key": "vikram",
            "email": "vikram@offline.in",
            "display_name": "Vikramaditya Rao",
            "dob": date(2001, 12, 1),
            "gender": "man",
            "interested_in": "women",
            "location": "Kilpauk, Chennai",
            "lat": 13.08,
            "lng": 80.24,
            "intention": "serious_relationship",
            "occupation": "Pediatric Resident • Kilpauk",
            "bio": "Surviving hospital shifts on filter kaapi, Settlers of Catan, and stand-up comedy shows. Value warmth, humor, and actually showing up.",
            "interests": ["Board Games", "Stand-up Comedy", "Badminton", "Filter Kaapi", "Running"],
            "prompts": [
                ("The quickest way to win me over is...", "Teaming up against me in Catan — and actually negotiating fair trades."),
                ("My ideal Sunday morning looks like...", "A slow 5K around Anna Nagar Tower Park followed by crispy dosa."),
            ],
            "photos": [
                ("vikram_1.jpg", "Evening board game table in Kilpauk", (175, 95, 70), (242, 234, 224)),
                ("venue_south_indian_dinner.jpg", "Post-run crispy masala dosa & kaapi", (175, 95, 70), (242, 234, 224)),
            ],
        },
    ]

    hinge_extras_by_key = {
        "aarav": dict(pronouns="he/him", hometown="Madurai", height_cm=178, education_level="B.Tech, Computer Science", languages="English, Tamil", drinking="Socially", smoking="No", exercise="4x/week", pets="Likes dogs", family_plans="Open to kids"),
        "meera": dict(pronouns="she/her", hometown="Coimbatore", height_cm=165, education_level="M.Des / UX Research", languages="English, Tamil", drinking="Rarely", smoking="No", exercise="Yoga & walks", pets="Has a cat", family_plans="Wants kids"),
        "ananya": dict(pronouns="she/her", hometown="Kochi", height_cm=168, education_level="M.Sc Marine Biology", languages="English, Malayalam, Tamil", drinking="Socially", smoking="No", exercise="Daily cycling", pets="Loves dogs", family_plans="Open to kids"),
        "diya": dict(pronouns="she/her", hometown="Bengaluru", height_cm=163, education_level="B.Arch", languages="English, Tamil, Kannada", drinking="Socially", smoking="No", exercise="2-3x/week", pets="No pets", family_plans="Wants kids"),
        "nithya": dict(pronouns="she/her", hometown="Chennai", height_cm=164, education_level="B.Des", languages="English, Tamil", drinking="Socially", smoking="No", exercise="Running & treks", pets="Dog person", family_plans="Not sure yet"),
        "shruti": dict(pronouns="she/her", hometown="Pune", height_cm=161, education_level="M.Des Candidate", languages="English, Hindi, Marathi", drinking="Rarely", smoking="No", exercise="Cycling", pets="Likes both", family_plans="Open to kids"),
        "kavya": dict(pronouns="she/her", hometown="Mysuru", height_cm=166, education_level="Culinary Arts & Journalism", languages="English, Kannada, Tamil", drinking="Socially", smoking="No", exercise="Morning walks", pets="Cat person", family_plans="Wants kids"),
        "tara": dict(pronouns="she/her", hometown="Kolkata", height_cm=162, education_level="M.A. Literature", languages="English, Bengali, Hindi", drinking="Socially", smoking="No", exercise="Pilates & walks", pets="Bookstore cats", family_plans="Open to kids"),
        "rohan": dict(pronouns="he/him", hometown="Mumbai", height_cm=181, education_level="Film & Media", languages="English, Hindi, Marathi", drinking="Socially", smoking="No", exercise="Surfing & badminton", pets="Loves dogs", family_plans="Open to kids"),
        "vikram": dict(pronouns="he/him", hometown="Hyderabad", height_cm=176, education_level="M.D. Pediatrics", languages="English, Telugu, Hindi", drinking="Rarely", smoking="No", exercise="5K runs", pets="No pets", family_plans="Wants kids"),
    }

    users_by_key: Dict[str, User] = {}
    for spec in seed_users_spec:
        u = User(
            email=spec["email"],
            password_hash=demo_hash,
            auth_provider="local",
            is_active=True,
            age_verified_18_plus=True,
            accepted_terms_at=now,
            accepted_privacy_at=now,
        )
        db.add(u)
        db.flush()

        extras = hinge_extras_by_key.get(spec["key"], {})
        p = Profile(
            user_id=u.id,
            display_name=spec["display_name"],
            date_of_birth=spec["dob"],
            bio=spec["bio"],
            gender=spec["gender"],
            pronouns=extras.get("pronouns"),
            interested_in=spec["interested_in"],
            location=spec["location"],
            hometown=extras.get("hometown"),
            height_cm=extras.get("height_cm"),
            education_level=extras.get("education_level"),
            languages=extras.get("languages"),
            drinking=extras.get("drinking"),
            smoking=extras.get("smoking"),
            exercise=extras.get("exercise"),
            pets=extras.get("pets"),
            family_plans=extras.get("family_plans"),
            approximate_latitude=spec["lat"],
            approximate_longitude=spec["lng"],
            location_sharing_consent=True,
            relationship_intention=spec["intention"],
            occupation_or_college=spec["occupation"],
            preferred_age_min=20,
            preferred_age_max=30,
            preferred_max_distance_km=50,
            onboarding_completed=True,
        )
        db.add(p)

        u.interests = [interests_map[name] for name in spec["interests"] if name in interests_map]

        for order, (q, a) in enumerate(spec["prompts"]):
            db.add(ProfilePrompt(user_id=u.id, question=q, answer=a, display_order=order))

        for order, (fname, caption, accent, bg) in enumerate(spec["photos"]):
            asset_file = settings.SEED_ASSETS_DIR / fname
            _ensure_fallback_portrait(asset_file, accent, bg, spec["display_name"][:2].upper())
            db.add(
                ProfilePhoto(
                    user_id=u.id,
                    storage_path=f"/api/media/seed/{fname}",
                    caption=caption,
                    display_order=order,
                )
            )

        users_by_key[spec["key"]] = u

    db.flush()

    wavelength_seeds = {
        "kavya": (
            "You come alive in tactile, sensory routines — early morning baking, neighborhood coffee, and lingering dinner conversations where nobody checks their phone.",
            {"social_energy": "balanced_warm", "communication_style": "Observant & expressive", "core_values": ["Emotional honesty", "Shared rituals", "Curiosity"], "keywords": ["coffee", "cooking", "books", "cinema", "slow-living", "warm"]},
        ),
        "diya": (
            "You notice quiet beauty in architecture, stories, and people. You connect best through unhurried walks, creative rabbit holes, and gentle playfulness.",
            {"social_energy": "quiet_reflective", "communication_style": "Thoughtful & steady", "core_values": ["Intentionality", "Creativity", "Kindness"], "keywords": ["architecture", "cinema", "board-games", "coffee", "books", "calm"]},
        ),
        "nithya": (
            "You balance grounded adventure with sharp humor — happiest trading playful banter on a dawn trail or swapping discoveries in an independent bookshop.",
            {"social_energy": "curious_outgoing", "communication_style": "Witty & direct", "core_values": ["Authenticity", "Adventure", "Humor"], "keywords": ["trekking", "art", "food", "running", "direct", "outdoors"]},
        ),
        "tara": (
            "You value emotional tenderness and intellectual sparks equally, thriving with someone who is gentle, articulate, and happy to spend an afternoon browsing old shelves.",
            {"social_energy": "quiet_reflective", "communication_style": "Reflective & warm", "core_values": ["Depth", "Gentleness", "Curiosity"], "keywords": ["books", "music", "art", "coffee", "slow-living", "thoughtful"]},
        ),
        "rohan": (
            "You seek genuine momentum rather than curated small talk — drawn to early mornings, visual storytelling, and partners who bring real warmth to spontaneous plans.",
            {"social_energy": "curious_outgoing", "communication_style": "Open & grounded", "core_values": ["Presence", "Craft", "Spontaneity"], "keywords": ["cinema", "photography", "surfing", "music", "badminton", "active"]},
        ),
        "vikram": (
            "Beneath busy hospital weeks, you protect simple rituals — competitive games with friends, filter coffee runs, and showing up consistently for the people you care about.",
            {"social_energy": "balanced_warm", "communication_style": "Warm & humorous", "core_values": ["Reliability", "Humor", "Family warmth"], "keywords": ["board-games", "comedy", "badminton", "running", "coffee", "steady"]},
        ),
    }
    for key, (narrative, traits) in wavelength_seeds.items():
        target_u = users_by_key.get(key)
        if target_u:
            db.add(
                AIInterview(
                    user_id=target_u.id,
                    status="completed",
                    turn_count=4,
                    transcript=[{"role": "assistant", "content": narrative, "created_at": now.isoformat()}],
                    summary_narrative=narrative,
                    extracted_traits=traits,
                )
            )
    db.flush()

    aarav = users_by_key["aarav"]
    meera = users_by_key["meera"]
    ananya = users_by_key["ananya"]
    diya = users_by_key["diya"]
    nithya = users_by_key["nithya"]
    shruti = users_by_key["shruti"]
    rohan = users_by_key["rohan"]
    vikram = users_by_key["vikram"]
    tara = users_by_key["tara"]

    # 1. Accepted likes -> Matches & Conversations for Aarav (2 occupied slots out of 3)
    like_aarav_meera = Like(
        sender_id=aarav.id,
        receiver_id=meera.id,
        target_type="prompt",
        target_preview="A Chennai spot I keep coming back to...",
        comment="Amethyst right after rain is elite! Have you tried Beachville in Alwarpet yet?",
        status="accepted",
        created_at=now - timedelta(days=3),
        responded_at=now - timedelta(days=2, hours=20),
    )
    like_ananya_aarav = Like(
        sender_id=ananya.id,
        receiver_id=aarav.id,
        target_type="prompt",
        target_preview="My ideal Sunday morning looks like...",
        comment="Velachery badminton + pongal sounds like the cleanest Sunday routine in Chennai.",
        status="accepted",
        created_at=now - timedelta(days=4),
        responded_at=now - timedelta(days=3, hours=18),
    )
    like_aarav_shruti = Like(
        sender_id=aarav.id,
        receiver_id=shruti.id,
        target_type="prompt",
        target_preview="What I am looking forward to doing offline this month...",
        comment="Congrats on wrapping up the thesis! What's your go-to board game for a marathon?",
        status="accepted",
        created_at=now - timedelta(days=1, hours=12),
        responded_at=now - timedelta(days=1, hours=4),
    )
    # Pending incoming likes to Aarav (visible in Incoming Interests!)
    like_diya_aarav = Like(
        sender_id=diya.id,
        receiver_id=aarav.id,
        target_type="prompt",
        target_preview="I could talk about movies for hours.",
        comment="Do you stand by Mani Ratnam's 90s run or are we debating new-wave Tamil cinema over filter coffee?",
        status="pending",
        created_at=now - timedelta(hours=8),
    )
    like_nithya_aarav = Like(
        sender_id=nithya.id,
        receiver_id=aarav.id,
        target_type="photo",
        target_preview="Morning trek near Nagala Hills",
        comment="Was that the Nagala east trail? I've been meaning to plan a sunrise trek before summer hits.",
        status="pending",
        created_at=now - timedelta(hours=3),
    )
    # Pending incoming like to Meera from Rohan
    like_rohan_meera = Like(
        sender_id=rohan.id,
        receiver_id=meera.id,
        target_type="photo",
        target_preview="Film roll from Mylapore morning walk",
        comment="What 35mm stock did you shoot this on? The Mylapore tank light looks gorgeous.",
        status="pending",
        created_at=now - timedelta(hours=6),
    )
    db.add_all(
        [
            like_aarav_meera,
            like_ananya_aarav,
            like_aarav_shruti,
            like_diya_aarav,
            like_nithya_aarav,
            like_rohan_meera,
        ]
    )
    db.flush()

    def _canonical_match(u_a: User, u_b: User, origin_like: Like) -> Match:
        u1, u2 = sorted([u_a.id, u_b.id])
        m = Match(user1_id=u1, user2_id=u2, origin_like_id=origin_like.id, status="active")
        db.add(m)
        db.flush()
        return m

    match_aarav_meera = _canonical_match(aarav, meera, like_aarav_meera)
    match_aarav_ananya = _canonical_match(aarav, ananya, like_ananya_aarav)
    match_aarav_shruti = _canonical_match(aarav, shruti, like_aarav_shruti)  # Ready match awaiting chat start!

    # Conversation 1: Aarav <-> Meera (active, rich messages + proposed Date Plan!)
    conv_meera = Conversation(
        match_id=match_aarav_meera.id,
        status="active",
        created_at=now - timedelta(days=2),
        updated_at=now - timedelta(minutes=25),
    )
    # Conversation 2: Aarav <-> Ananya (active with mutual close requested by Ananya so evaluator can test 1-click slot release!)
    conv_ananya = Conversation(
        match_id=match_aarav_ananya.id,
        status="active",
        close_requested_by=ananya.id,
        created_at=now - timedelta(days=3),
        updated_at=now - timedelta(hours=5),
    )
    db.add_all([conv_meera, conv_ananya])
    db.flush()

    db.add_all(
        [
            Message(
                conversation_id=conv_meera.id,
                sender_id=aarav.id,
                content='Connected on "A Chennai spot I keep coming back to...": "Amethyst right after rain is elite! Have you tried Beachville in Alwarpet yet?"',
                message_type="system",
                created_at=now - timedelta(days=2),
                read_at=now - timedelta(days=2),
            ),
            Message(
                conversation_id=conv_meera.id,
                sender_id=meera.id,
                content="I have! Their iced pour-over is genuinely dangerous for my weekend reading budget.",
                message_type="text",
                created_at=now - timedelta(days=1, hours=18),
                read_at=now - timedelta(days=1, hours=17),
            ),
            Message(
                conversation_id=conv_meera.id,
                sender_id=aarav.id,
                content="Love that. Instead of texting all week, would you want to meet halfway around Nungambakkam or Alwarpet this Saturday evening?",
                message_type="text",
                created_at=now - timedelta(days=1, hours=10),
                read_at=now - timedelta(days=1, hours=9),
            ),
            Message(
                conversation_id=conv_meera.id,
                sender_id=meera.id,
                content="Yes! I generated a relaxed café + garden walk + dinner plan right around ₹1,000 for us — tell me what you think!",
                message_type="text",
                created_at=now - timedelta(minutes=30),
                read_at=None,
            ),
            Message(
                conversation_id=conv_ananya.id,
                sender_id=ananya.id,
                content="Hey Aarav! Super glad we connected — work got hectic with coastal fieldwork for the next month, so I'm wrapping up my active chats.",
                message_type="text",
                created_at=now - timedelta(hours=6),
                read_at=now - timedelta(hours=5, minutes=30),
            ),
            Message(
                conversation_id=conv_ananya.id,
                sender_id=ananya.id,
                content="Ananya Iyer proposed wrapping up this conversation mutually. Confirm to close and release both slots.",
                message_type="system",
                created_at=now - timedelta(hours=5),
                read_at=None,
            ),
        ]
    )

    # Seed Date Plan v1 in Aarav <-> Meera conversation using real curated venues
    v_map = {v.venue_id: v for v in CURATED_CHENNAI_VENUES}
    v1, v2, v3 = v_map["chn_writers_cafe"], v_map["chn_semmozhi"], v_map["chn_sangeetha"]
    sample_itinerary = {
        "title": "Saturday Evening: Slow Evening around Royapettah & Nungambakkam",
        "summary": "Balanced midpoint near Nungambakkam, Chennai for Velachery, Chennai & Anna Nagar, Chennai — tailored for a casual and relaxed outing within ₹1000.",
        "data_source": "demo_curated",
        "planner_mode": "demo_rule_based",
        "is_demo_mode": True,
        "demo_notice": (
            "Demo Mode active: built using curated Chennai demo venue catalog (no live Google Places key configured) "
            "and deterministic Demo Mode itinerary composer (no live LLM API key configured). All venues are real Chennai spots from our curated catalog."
        ),
        "meeting_area": "Nungambakkam, Chennai",
        "person_a_travel": "~28 mins (9.1 km) from Velachery, Chennai to Nungambakkam, Chennai",
        "person_b_travel": "~15 mins (4.7 km) from Anna Nagar, Chennai to Nungambakkam, Chennai",
        "total_estimated_cost_inr": v1.estimated_cost_for_two_inr + v2.estimated_cost_for_two_inr + v3.estimated_cost_for_two_inr,
        "within_budget": True,
        "booking_notice": "No automatic bookings or payments are made in the MVP. Please double-check live hours before heading out.",
        "stops": [
            {
                "order": 1,
                "time_slot": "6:00 PM",
                "category": v1.category,
                "venue_id": v1.venue_id,
                "venue_name": v1.name,
                "address": v1.address,
                "neighborhood": v1.neighborhood,
                "maps_url": v1.maps_url,
                "opening_hours": v1.opening_hours,
                "estimated_cost_inr": v1.estimated_cost_for_two_inr,
                "travel_from_previous": "Starting point near your midpoint area",
                "why_recommended": "Quiet bookstore café in Gopalapuram — ideal low-pressure opener over coffee.",
                "verified_source": "demo_curated",
                "photo_url": v1.photo_url,
            },
            {
                "order": 2,
                "time_slot": "7:00 PM",
                "category": v2.category,
                "venue_id": v2.venue_id,
                "venue_name": v2.name,
                "address": v2.address,
                "neighborhood": v2.neighborhood,
                "maps_url": v2.maps_url,
                "opening_hours": v2.opening_hours,
                "estimated_cost_inr": v2.estimated_cost_for_two_inr,
                "travel_from_previous": "~5 min walk (0.7 km) from Writer's Café",
                "why_recommended": "Easy greenery stroll right on Cathedral Rd before dinner.",
                "verified_source": "demo_curated",
                "photo_url": v2.photo_url,
            },
            {
                "order": 3,
                "time_slot": "8:00 PM",
                "category": v3.category,
                "venue_id": v3.venue_id,
                "venue_name": v3.name,
                "address": v3.address,
                "neighborhood": v3.neighborhood,
                "maps_url": v3.maps_url,
                "opening_hours": v3.opening_hours,
                "estimated_cost_inr": v3.estimated_cost_for_two_inr,
                "travel_from_previous": "~15 min auto/cab (4.8 km) from Semmozhi Poonga Botanical Garden",
                "why_recommended": "Warm, comfortable South Indian dinner keeping the entire evening under ₹1,000.",
                "verified_source": "demo_curated",
                "photo_url": v3.photo_url,
            },
        ],
    }
    seeded_plan = DatePlan(
        conversation_id=conv_meera.id,
        proposed_by=meera.id,
        budget=1000,
        preferred_date="Saturday Evening",
        preferences={
            "time_range": "6:00 PM - 9:30 PM",
            "person_a_area": "Velachery, Chennai",
            "person_b_area": "Anna Nagar, Chennai",
            "budget_inr": 1000,
            "preferred_activities": ["cafes", "books", "walk"],
            "food_preferences": ["veg", "south indian"],
            "atmosphere": "casual and relaxed",
            "travel_preference": "short auto or metro",
        },
        itinerary=sample_itinerary,
        status="proposed",
        version=1,
    )
    db.add(seeded_plan)
    db.flush()
    db.add(
        DatePlanVote(
            date_plan_id=seeded_plan.id,
            user_id=meera.id,
            decision="approved",
            note="Really like the bookstore + walk flow!",
        )
    )

    # Seed Friends Activity Posts (strictly separate social discovery)
    act1 = ActivityPost(
        creator_id=aarav.id,
        title="Sunday Morning Badminton Doubles at Velachery",
        description="Looking for intermediate/casual players for 90 minutes of doubles at a wooden court near Velachery bypass, followed by hot filter coffee nearby.",
        activity_type="badminton",
        location="Velachery, Chennai",
        event_time=now + timedelta(days=3, hours=10),
        max_participants=4,
        format_preference="group",
        visibility="public",
        status="open",
    )
    act2 = ActivityPost(
        creator_id=rohan.id,
        title="Mylapore Dawn Heritage & Street Photography Walk",
        description="Bringing 35mm and digital cameras around Kapaleeshwarar Tank and Chitrakulam at golden light. Beginners totally welcome!",
        activity_type="photography",
        location="Mylapore, Chennai",
        event_time=now + timedelta(days=4, hours=8),
        max_participants=8,
        format_preference="group",
        visibility="public",
        status="open",
    )
    act3 = ActivityPost(
        creator_id=tara.id,
        title="Alwarpet Indie Bookshop & Café Hopping",
        description="Afternoon crawl between independent bookstores and specialty roasters in Alwarpet. Bring a book recommendation to swap!",
        activity_type="cafe_hopping",
        location="Alwarpet, Chennai",
        event_time=now + timedelta(days=5, hours=16),
        max_participants=5,
        format_preference="group",
        visibility="public",
        status="open",
    )
    act4 = ActivityPost(
        creator_id=ananya.id,
        title="Weekend Sunrise Cycling Group along ECR",
        description="Easy 22 km coastal pace from Thiruvanmiyur RTO toward Kovalam with a tender coconut stop on the return leg.",
        activity_type="cycling",
        location="Thiruvanmiyur, Chennai",
        event_time=now + timedelta(days=6, hours=6),
        max_participants=10,
        format_preference="group",
        visibility="public",
        status="open",
    )
    act5 = ActivityPost(
        creator_id=vikram.id,
        title="Catan & Azul Board-Game Evening in Mylapore",
        description="Booking a big table at The Board Room for 3 hours of strategy games. Happy to teach rules if it's your first time!",
        activity_type="board_games",
        location="Mylapore, Chennai",
        event_time=now + timedelta(days=2, hours=18),
        max_participants=6,
        format_preference="group",
        visibility="public",
        status="open",
    )
    act6 = ActivityPost(
        creator_id=meera.id,
        title="1-on-1 Indie Acoustic Gig Buddy at Museum Theatre",
        description="Have a spare pass for an acoustic indie set on Saturday evening — looking for a fellow live music fan to tag along.",
        activity_type="concert",
        location="Egmore, Chennai",
        event_time=now + timedelta(days=4, hours=19),
        max_participants=2,
        format_preference="one_to_one",
        visibility="public",
        status="open",
    )
    db.add_all([act1, act2, act3, act4, act5, act6])
    db.flush()

    db.add_all(
        [
            ActivityParticipant(
                activity_post_id=act1.id,
                user_id=rohan.id,
                status="accepted",
                intro_note="Count me in! I play doubles most weekends.",
            ),
            ActivityParticipant(
                activity_post_id=act1.id,
                user_id=vikram.id,
                status="pending",
                intro_note="Off hospital duty Sunday morning — would love to join for a couple of games!",
            ),
            ActivityParticipant(
                activity_post_id=act2.id,
                user_id=meera.id,
                status="accepted",
                intro_note="Bringing my Olympus film body!",
            ),
            ActivityParticipant(
                activity_post_id=act5.id,
                user_id=diya.id,
                status="accepted",
                intro_note="Huge Azul fan, see you at 6!",
            ),
        ]
    )

    db.commit()
