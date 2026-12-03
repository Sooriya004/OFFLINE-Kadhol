from dataclasses import dataclass
import math
from typing import Dict, List, Optional
from urllib.parse import quote_plus

import httpx

from app.core.config import get_settings
from app.core.security import haversine_km


@dataclass(frozen=True)
class VerifiedPlace:
    venue_id: str
    name: str
    address: str
    neighborhood: str
    latitude: float
    longitude: float
    category: str  # "cafe" | "activity" | "dinner" | "dessert" | "walk"
    estimated_cost_for_two_inr: int
    opening_hours: str
    open_hour: int  # 24h local time
    close_hour: int  # 24h local time
    tags: tuple[str, ...]
    maps_url: str
    source: str  # "google_places" | "demo_curated"
    photo_url: Optional[str] = None


CHENNAI_AREA_HUBS: Dict[str, tuple[float, float, str]] = {
    "velachery": (12.975, 80.221, "Velachery, Chennai"),
    "anna nagar": (13.085, 80.210, "Anna Nagar, Chennai"),
    "nungambakkam": (13.057, 80.243, "Nungambakkam, Chennai"),
    "alwarpet": (13.033, 80.253, "Alwarpet, Chennai"),
    "mylapore": (13.034, 80.268, "Mylapore, Chennai"),
    "adyar": (13.006, 80.257, "Adyar, Chennai"),
    "besant nagar": (13.000, 80.267, "Besant Nagar, Chennai"),
    "t. nagar": (13.042, 80.234, "T. Nagar, Chennai"),
    "t nagar": (13.042, 80.234, "T. Nagar, Chennai"),
    "royapettah": (13.054, 80.264, "Royapettah, Chennai"),
    "egmore": (13.073, 80.261, "Egmore, Chennai"),
    "kilpauk": (13.081, 80.242, "Kilpauk, Chennai"),
    "guindy": (13.007, 80.221, "Guindy, Chennai"),
    "thiruvanmiyur": (12.983, 80.260, "Thiruvanmiyur, Chennai"),
    "omr": (12.942, 80.236, "OMR / Thoraipakkam, Chennai"),
    "thoraipakkam": (12.942, 80.236, "OMR / Thoraipakkam, Chennai"),
    "porur": (13.038, 80.159, "Porur, Chennai"),
}

GLOBAL_CITY_HUBS: Dict[str, tuple[float, float, str]] = {
    **CHENNAI_AREA_HUBS,
    "indiranagar": (12.978, 77.640, "Indiranagar, Bengaluru"),
    "koramangala": (12.935, 77.624, "Koramangala, Bengaluru"),
    "bengaluru": (12.971, 77.594, "Bengaluru"),
    "bangalore": (12.971, 77.594, "Bengaluru"),
    "bandra": (19.060, 72.830, "Bandra, Mumbai"),
    "mumbai": (19.076, 72.877, "Mumbai"),
    "hauz khas": (28.549, 77.204, "Hauz Khas, New Delhi"),
    "new delhi": (28.613, 77.209, "New Delhi"),
    "delhi": (28.613, 77.209, "Delhi"),
    "jubilee hills": (17.432, 78.407, "Jubilee Hills, Hyderabad"),
    "hyderabad": (17.385, 78.486, "Hyderabad"),
    "koregaon park": (18.536, 73.893, "Koregaon Park, Pune"),
    "pune": (18.520, 73.856, "Pune"),
    "kochi": (9.965, 76.242, "Fort Kochi, Kochi"),
    "kolkata": (22.553, 88.353, "Park Street, Kolkata"),
    "london": (51.522, -0.080, "Shoreditch, London"),
    "new york": (40.712, -74.006, "New York"),
    "san francisco": (37.760, -122.421, "San Francisco"),
    "singapore": (1.286, 103.828, "Tiong Bahru, Singapore"),
}

_HUB_GEOCODE_CACHE: Dict[str, tuple[float, float, str]] = {}


def _maps_search_url(name: str, address: str) -> str:
    query = quote_plus(f"{name}, {address}")
    return f"https://www.google.com/maps/search/?api=1&query={query}"


CURATED_CHENNAI_VENUES: List[VerifiedPlace] = [
    VerifiedPlace(
        venue_id="chn_writers_cafe",
        name="Writer's Café",
        address="98, Peters Rd, Gopalapuram, Chennai 600086",
        neighborhood="Royapettah / Gopalapuram",
        latitude=13.052,
        longitude=80.257,
        category="cafe",
        estimated_cost_for_two_inr=450,
        opening_hours="9:00 AM – 10:30 PM (Demo catalog hours)",
        open_hour=9,
        close_hour=22,
        tags=("cafes", "books", "quiet", "veg", "casual", "coffee"),
        maps_url=_maps_search_url("Writer's Cafe", "98 Peters Rd Gopalapuram Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_cafe_books.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_amethyst",
        name="Amethyst Café",
        address="Whites Rd, Next to Corporation Bank, Royapettah, Chennai 600014",
        neighborhood="Royapettah",
        latitude=13.055,
        longitude=80.261,
        category="cafe",
        estimated_cost_for_two_inr=750,
        opening_hours="10:00 AM – 11:00 PM (Demo catalog hours)",
        open_hour=10,
        close_hour=23,
        tags=("cafes", "garden", "quiet", "artsy", "romantic", "continental", "veg"),
        maps_url=_maps_search_url("Amethyst Cafe", "Whites Rd Royapettah Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_garden_courtyard.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_beachville",
        name="Beachville Coffee Roasters",
        address="22, 1st Cross St, Seethammal Colony, Alwarpet, Chennai 600018",
        neighborhood="Alwarpet",
        latitude=13.035,
        longitude=80.252,
        category="cafe",
        estimated_cost_for_two_inr=500,
        opening_hours="8:00 AM – 10:00 PM (Demo catalog hours)",
        open_hour=8,
        close_hour=22,
        tags=("cafes", "specialty coffee", "quiet", "casual", "veg"),
        maps_url=_maps_search_url("Beachville Coffee Roasters", "Alwarpet Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_cafe_books.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_brew_room",
        name="The Brew Room at The Savera",
        address="146, Dr Radhakrishnan Salai, Mylapore, Chennai 600004",
        neighborhood="Mylapore",
        latitude=13.044,
        longitude=80.261,
        category="cafe",
        estimated_cost_for_two_inr=650,
        opening_hours="8:00 AM – 11:00 PM (Demo catalog hours)",
        open_hour=8,
        close_hour=23,
        tags=("cafes", "garden", "casual", "coffee", "veg"),
        maps_url=_maps_search_url("The Brew Room", "Dr Radhakrishnan Salai Mylapore Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_garden_courtyard.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_coffee_1999",
        name="Coffee Since 1999",
        address="2nd Ave, Block Y, Anna Nagar, Chennai 600040",
        neighborhood="Anna Nagar",
        latitude=13.085,
        longitude=80.214,
        category="cafe",
        estimated_cost_for_two_inr=420,
        opening_hours="10:00 AM – 11:00 PM (Demo catalog hours)",
        open_hour=10,
        close_hour=23,
        tags=("cafes", "casual", "budget", "metro", "veg"),
        maps_url=_maps_search_url("Coffee Since 1999", "Anna Nagar Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_cafe_books.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_semmozhi",
        name="Semmozhi Poonga Botanical Garden",
        address="Cathedral Rd & Anna Salai Junction, Teynampet, Chennai 600086",
        neighborhood="Nungambakkam / Teynampet",
        latitude=13.051,
        longitude=80.251,
        category="walk",
        estimated_cost_for_two_inr=60,
        opening_hours="10:00 AM – 7:00 PM (Closed Tuesdays)",
        open_hour=10,
        close_hour=19,
        tags=("outdoors", "walk", "quiet", "nature", "budget", "metro"),
        maps_url=_maps_search_url("Semmozhi Poonga", "Cathedral Rd Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_botanical_walk.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_board_room",
        name="The Board Room",
        address="73, Luz Church Rd, Mylapore, Chennai 600004",
        neighborhood="Mylapore",
        latitude=13.035,
        longitude=80.264,
        category="activity",
        estimated_cost_for_two_inr=500,
        opening_hours="12:00 PM – 10:30 PM (Demo catalog hours)",
        open_hour=12,
        close_hour=22,
        tags=("board games", "games", "lively", "playful", "casual", "cafes"),
        maps_url=_maps_search_url("The Board Room", "Luz Church Rd Mylapore Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_boardgames_bistro.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_higginbothams",
        name="Higginbothams Historic Bookshop",
        address="116, Anna Salai (Mount Rd), Chennai 600002",
        neighborhood="Mount Road / Egmore",
        latitude=13.068,
        longitude=80.267,
        category="activity",
        estimated_cost_for_two_inr=0,
        opening_hours="9:30 AM – 8:00 PM (Demo catalog hours)",
        open_hour=9,
        close_hour=20,
        tags=("books", "culture", "heritage", "quiet", "budget", "metro"),
        maps_url=_maps_search_url("Higginbothams", "Anna Salai Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/tara_2.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_egmore_museum",
        name="Government Museum & Art Gallery",
        address="Pantheon Rd, Egmore, Chennai 600008",
        neighborhood="Egmore",
        latitude=13.072,
        longitude=80.257,
        category="activity",
        estimated_cost_for_two_inr=100,
        opening_hours="9:30 AM – 5:00 PM (Closed Fridays)",
        open_hour=9,
        close_hour=17,
        tags=("culture", "art", "museums", "quiet", "budget", "metro"),
        maps_url=_maps_search_url("Government Museum Egmore", "Pantheon Rd Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/diya_2.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_forum_art",
        name="Forum Art Gallery",
        address="57, 5th St, Padmanabha Nagar, Adyar, Chennai 600020",
        neighborhood="Adyar",
        latitude=13.005,
        longitude=80.258,
        category="activity",
        estimated_cost_for_two_inr=0,
        opening_hours="11:00 AM – 7:00 PM (Closed Sundays)",
        open_hour=11,
        close_hour=19,
        tags=("art", "culture", "quiet", "artsy", "budget"),
        maps_url=_maps_search_url("Forum Art Gallery", "Padmanabha Nagar Adyar Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/diya_2.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_odyssey",
        name="Odyssey Bookstore & Curios",
        address="45, 1st Main Rd, Gandhi Nagar, Adyar, Chennai 600020",
        neighborhood="Adyar",
        latitude=13.008,
        longitude=80.254,
        category="activity",
        estimated_cost_for_two_inr=0,
        opening_hours="10:00 AM – 9:00 PM (Demo catalog hours)",
        open_hour=10,
        close_hour=21,
        tags=("books", "culture", "casual", "quiet", "budget"),
        maps_url=_maps_search_url("Odyssey Bookstore", "Gandhi Nagar Adyar Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/tara_2.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_elliots_beach",
        name="Elliot's Beach Promenade (Bessy)",
        address="6th Ave, Besant Nagar, Chennai 600090",
        neighborhood="Besant Nagar",
        latitude=13.000,
        longitude=80.272,
        category="walk",
        estimated_cost_for_two_inr=120,
        opening_hours="Open 24 hours (Best 5:00 PM – 8:30 PM)",
        open_hour=5,
        close_hour=23,
        tags=("beach", "walk", "outdoors", "sunset", "casual", "budget"),
        maps_url=_maps_search_url("Elliot's Beach", "Besant Nagar Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_coastal_beach.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_mylapore_tank",
        name="Kapaleeshwarar Temple Tank Promenade",
        address="Mada St, Vinayaka Nagar Colony, Mylapore, Chennai 600004",
        neighborhood="Mylapore",
        latitude=13.033,
        longitude=80.269,
        category="walk",
        estimated_cost_for_two_inr=100,
        opening_hours="5:30 AM – 9:00 PM (Evening stroll ideal)",
        open_hour=6,
        close_hour=21,
        tags=("heritage", "culture", "walk", "photography", "casual", "budget"),
        maps_url=_maps_search_url("Kapaleeshwarar Temple Tank", "Mylapore Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/meera_2.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_tower_park",
        name="Anna Nagar Tower Park",
        address="3rd Main Rd, X Block, Anna Nagar, Chennai 600040",
        neighborhood="Anna Nagar",
        latitude=13.086,
        longitude=80.212,
        category="walk",
        estimated_cost_for_two_inr=40,
        opening_hours="5:30 AM – 8:00 PM (Demo catalog hours)",
        open_hour=6,
        close_hour=20,
        tags=("outdoors", "walk", "casual", "budget", "metro"),
        maps_url=_maps_search_url("Anna Nagar Tower Park", "Anna Nagar Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_botanical_walk.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_sangeetha",
        name="Sangeetha Veg Restaurant",
        address="7, Gandhi Nagar 1st Main Rd, Adyar, Chennai 600020",
        neighborhood="Adyar",
        latitude=13.008,
        longitude=80.256,
        category="dinner",
        estimated_cost_for_two_inr=450,
        opening_hours="7:00 AM – 10:30 PM (Demo catalog hours)",
        open_hour=7,
        close_hour=22,
        tags=("south indian", "veg", "casual dining", "budget", "dinner"),
        maps_url=_maps_search_url("Sangeetha Veg Restaurant", "Gandhi Nagar Adyar Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_south_indian_dinner.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_chamiers",
        name="Chamiers Café & Courtyard",
        address="106, Chamiers Rd, RA Puram, Chennai 600028",
        neighborhood="Alwarpet / RA Puram",
        latitude=13.027,
        longitude=80.252,
        category="dinner",
        estimated_cost_for_two_inr=900,
        opening_hours="8:00 AM – 11:00 PM (Demo catalog hours)",
        open_hour=8,
        close_hour=23,
        tags=("continental", "cafes", "casual dining", "romantic", "artsy", "veg"),
        maps_url=_maps_search_url("Chamiers Cafe", "Chamiers Rd Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_garden_courtyard.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_ashvita",
        name="Ashvita Bistro",
        address="11, Bawa Rd, Alwarpet, Chennai 600018",
        neighborhood="Alwarpet",
        latitude=13.032,
        longitude=80.251,
        category="dinner",
        estimated_cost_for_two_inr=850,
        opening_hours="11:00 AM – 10:30 PM (Demo catalog hours)",
        open_hour=11,
        close_hour=22,
        tags=("artsy", "continental", "casual dining", "quiet", "veg", "non-veg"),
        maps_url=_maps_search_url("Ashvita Bistro", "11 Bawa Rd Alwarpet Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_garden_courtyard.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_pumpkin_tales",
        name="Pumpkin Tales",
        address="37, Bheemanna Garden St, Alwarpet, Chennai 600018",
        neighborhood="Alwarpet",
        latitude=13.031,
        longitude=80.255,
        category="dinner",
        estimated_cost_for_two_inr=1100,
        opening_hours="8:00 AM – 10:30 PM (Demo catalog hours)",
        open_hour=8,
        close_hour=22,
        tags=("continental", "casual dining", "warm", "veg", "non-veg"),
        maps_url=_maps_search_url("Pumpkin Tales", "Bheemanna Garden St Alwarpet Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_cafe_books.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_sandys",
        name="Sandy's Chocolate Laboratory",
        address="16, Wallace Garden 2nd St, Nungambakkam, Chennai 600006",
        neighborhood="Nungambakkam",
        latitude=13.060,
        longitude=80.249,
        category="dessert",
        estimated_cost_for_two_inr=550,
        opening_hours="9:00 AM – 11:30 PM (Demo catalog hours)",
        open_hour=9,
        close_hour=23,
        tags=("desserts", "coffee", "casual", "lively", "metro", "veg"),
        maps_url=_maps_search_url("Sandy's Chocolate Laboratory", "Nungambakkam Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_boardgames_bistro.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_ratna_cafe",
        name="Ratna Café",
        address="255, Triplicane High Rd, Triplicane, Chennai 600005",
        neighborhood="Triplicane / Royapettah",
        latitude=13.059,
        longitude=80.273,
        category="dinner",
        estimated_cost_for_two_inr=360,
        opening_hours="7:00 AM – 10:30 PM (Demo catalog hours)",
        open_hour=7,
        close_hour=22,
        tags=("south indian", "heritage", "budget", "veg", "casual dining"),
        maps_url=_maps_search_url("Ratna Cafe", "Triplicane High Rd Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_south_indian_dinner.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_murugan_idli",
        name="Murugan Idli Shop",
        address="6th Ave, Besant Nagar, Chennai 600090",
        neighborhood="Besant Nagar",
        latitude=12.999,
        longitude=80.271,
        category="dinner",
        estimated_cost_for_two_inr=350,
        opening_hours="7:00 AM – 10:30 PM (Demo catalog hours)",
        open_hour=7,
        close_hour=22,
        tags=("south indian", "veg", "budget", "beach", "casual dining"),
        maps_url=_maps_search_url("Murugan Idli Shop", "Besant Nagar Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_south_indian_dinner.jpg",
    ),
    VerifiedPlace(
        venue_id="chn_les_amis",
        name="Les Amis Gelato",
        address="13, 3rd Main Rd, RA Puram, Chennai 600028",
        neighborhood="RA Puram / Alwarpet",
        latitude=13.025,
        longitude=80.253,
        category="dessert",
        estimated_cost_for_two_inr=420,
        opening_hours="12:00 PM – 11:00 PM (Demo catalog hours)",
        open_hour=12,
        close_hour=23,
        tags=("desserts", "casual", "evening", "veg"),
        maps_url=_maps_search_url("Les Amis", "RA Puram Chennai"),
        source="demo_curated",
        photo_url="/api/media/seed/venue_garden_courtyard.jpg",
    ),
]


def resolve_area_point(area_name: str) -> tuple[float, float, str]:
    lowered = area_name.strip().lower()
    if lowered in _HUB_GEOCODE_CACHE:
        return _HUB_GEOCODE_CACHE[lowered]
    for key, (lat, lng, label) in GLOBAL_CITY_HUBS.items():
        if key in lowered:
            return lat, lng, label
    return 13.057, 80.243, area_name.strip() or "Central District"


async def resolve_area_point_async(area_name: str) -> tuple[float, float, str]:
    cleaned = area_name.strip()
    lowered = cleaned.lower()
    if not lowered:
        return 13.057, 80.243, "Central District"
    if lowered in _HUB_GEOCODE_CACHE:
        return _HUB_GEOCODE_CACHE[lowered]
    for key, (lat, lng, label) in GLOBAL_CITY_HUBS.items():
        if key in lowered:
            _HUB_GEOCODE_CACHE[lowered] = (lat, lng, label)
            return lat, lng, label

    settings = get_settings()
    if settings.ENVIRONMENT != "test":
        try:
            async with httpx.AsyncClient(
                timeout=4.5,
                headers={"User-Agent": "OFFLINE-DatingApp/1.0"},
            ) as client:
                resp = await client.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={"q": cleaned, "format": "json", "limit": 1},
                )
                if resp.status_code == 200:
                    rows = resp.json()
                    if rows:
                        lat = round(float(rows[0]["lat"]), 4)
                        lng = round(float(rows[0]["lon"]), 4)
                        display = ", ".join(rows[0].get("display_name", cleaned).split(",")[:2]).strip()
                        result = (lat, lng, display or cleaned)
                        _HUB_GEOCODE_CACHE[lowered] = result
                        return result
        except Exception:
            pass

    return 13.057, 80.243, cleaned


def _build_midpoint_dict(
    lat_a: float,
    lng_a: float,
    label_a: str,
    lat_b: float,
    lng_b: float,
    label_b: str,
) -> dict:
    mid_lat = (lat_a + lat_b) / 2.0
    mid_lng = (lng_a + lng_b) / 2.0

    best_hub = min(
        set(GLOBAL_CITY_HUBS.values()),
        key=lambda hub: math.hypot(hub[0] - mid_lat, hub[1] - mid_lng),
    )
    hub_dist = haversine_km(mid_lat, mid_lng, best_hub[0], best_hub[1]) or 0.0
    if hub_dist <= 18.0:
        hub_lat, hub_lng, hub_label = best_hub
    else:
        hub_lat, hub_lng = round(mid_lat, 4), round(mid_lng, 4)
        short_a = label_a.split(",")[0].strip()
        short_b = label_b.split(",")[0].strip()
        hub_label = short_a if short_a.lower() == short_b.lower() else f"Midpoint ({short_a} / {short_b})"

    dist_a = haversine_km(lat_a, lng_a, hub_lat, hub_lng) or 4.0
    dist_b = haversine_km(lat_b, lng_b, hub_lat, hub_lng) or 4.0
    mins_a = max(10, round(dist_a * 3.1))
    mins_b = max(10, round(dist_b * 3.1))

    return {
        "hub_label": hub_label,
        "hub_lat": hub_lat,
        "hub_lng": hub_lng,
        "person_a_label": label_a,
        "person_b_label": label_b,
        "person_a_travel": f"~{mins_a} mins ({dist_a} km) from {label_a} to {hub_label}",
        "person_b_travel": f"~{mins_b} mins ({dist_b} km) from {label_b} to {hub_label}",
    }


def compute_midpoint_hub(area_a: str, area_b: str) -> dict:
    lat_a, lng_a, label_a = resolve_area_point(area_a)
    lat_b, lng_b, label_b = resolve_area_point(area_b)
    return _build_midpoint_dict(lat_a, lng_a, label_a, lat_b, lng_b, label_b)


async def compute_midpoint_hub_async(area_a: str, area_b: str) -> dict:
    lat_a, lng_a, label_a = await resolve_area_point_async(area_a)
    lat_b, lng_b, label_b = await resolve_area_point_async(area_b)
    return _build_midpoint_dict(lat_a, lng_a, label_a, lat_b, lng_b, label_b)


async def search_verified_places(
    hub_lat: float,
    hub_lng: float,
    hub_label: str,
    activities: List[str],
    food_preferences: List[str],
) -> tuple[List[VerifiedPlace], str]:
    """
    Retrieve verified venues from Google Places API if configured, otherwise query live
    OpenStreetMap Overpass around the Chennai midpoint and blend with curated Chennai venues.
    Never invents venues.
    """
    settings = get_settings()
    if settings.active_places_provider == "google_places" and settings.GOOGLE_MAPS_API_KEY:
        try:
            places = await _fetch_google_places(
                api_key=settings.GOOGLE_MAPS_API_KEY,
                hub_lat=hub_lat,
                hub_lng=hub_lng,
                hub_label=hub_label,
                activities=activities,
                food_preferences=food_preferences,
            )
            if len(places) >= 3:
                return places, "google_places"
        except Exception:
            pass

    # Rank curated verified Chennai venues near the midpoint
    scored: List[tuple[float, VerifiedPlace]] = []
    wanted_tokens = {token.lower().strip() for token in activities + food_preferences if token.strip()}
    for venue in CURATED_CHENNAI_VENUES:
        dist = haversine_km(hub_lat, hub_lng, venue.latitude, venue.longitude) or 6.0
        tag_overlap = sum(1 for tag in venue.tags if any(w in tag or tag in w for w in wanted_tokens))
        score = (tag_overlap * 3.0) - (dist * 0.45)
        scored.append((score, venue))

    curated_ranked = [v for _, v in sorted(scored, key=lambda item: item[0], reverse=True)]

    # Attempt live OpenStreetMap Overpass query when outside test mode
    near_chennai = (haversine_km(hub_lat, hub_lng, 13.05, 80.25) or 0.0) <= 60.0
    if settings.ENVIRONMENT != "test":
        try:
            osm_places = await _fetch_osm_places(hub_lat, hub_lng, hub_label)
            if len(osm_places) >= 3:
                seen_names = {p.name.lower() for p in osm_places}
                if near_chennai:
                    combined = osm_places + [v for v in curated_ranked if v.name.lower() not in seen_names]
                    return combined, "openstreetmap"
                return osm_places, "openstreetmap"
        except Exception:
            pass

    return curated_ranked, "demo_curated"


async def _fetch_osm_places(hub_lat: float, hub_lng: float, hub_label: str) -> List[VerifiedPlace]:
    """Query live OpenStreetMap Overpass API for real cafes, restaurants, parks, and bookstores near midpoint."""
    overpass_url = "https://overpass-api.de/api/interpreter"
    query = f"""
    [out:json][timeout:8];
    (
      node["amenity"~"cafe|restaurant"](around:3000,{hub_lat},{hub_lng});
      node["leisure"="park"](around:3000,{hub_lat},{hub_lng});
      node["shop"="books"](around:3500,{hub_lat},{hub_lng});
      node["tourism"~"museum|gallery"](around:3500,{hub_lat},{hub_lng});
    );
    out body 25;
    """
    category_photos = {
        "cafe": "/api/media/seed/venue_cafe_books.jpg",
        "dinner": "/api/media/seed/venue_south_indian_dinner.jpg",
        "walk": "/api/media/seed/venue_botanical_walk.jpg",
        "activity": "/api/media/seed/tara_2.jpg",
    }
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.post(overpass_url, data={"data": query})
        resp.raise_for_status()
        elements = resp.json().get("elements", [])

    places: List[VerifiedPlace] = []
    seen: set[str] = set()
    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name")
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())

        amenity = tags.get("amenity", "")
        if amenity == "cafe":
            cat = "cafe"
            cost = 550
        elif amenity == "restaurant":
            cat = "dinner"
            cost = 700
        elif tags.get("leisure") == "park":
            cat = "walk"
            cost = 50
        else:
            cat = "activity"
            cost = 250

        street = tags.get("addr:street") or hub_label.split(",")[0]
        suburb = tags.get("addr:suburb") or tags.get("addr:city") or hub_label
        address = f"{street}, {suburb}" if street.lower() != suburb.lower() else suburb
        lat = float(el.get("lat", hub_lat))
        lon = float(el.get("lon", hub_lng))
        opening = tags.get("opening_hours") or "Check live hours via Maps link"
        cuisine = tags.get("cuisine", "")
        place_tags = tuple(t.strip().lower() for t in [cat, cuisine, suburb] if t)

        places.append(
            VerifiedPlace(
                venue_id=f"osm_{el.get('id')}",
                name=name,
                address=address,
                neighborhood=suburb,
                latitude=lat,
                longitude=lon,
                category=cat,
                estimated_cost_for_two_inr=cost,
                opening_hours=opening,
                open_hour=9,
                close_hour=22,
                tags=place_tags,
                maps_url=_maps_search_url(name, address),
                source="openstreetmap",
                photo_url=category_photos.get(cat, "/api/media/seed/venue_cafe_books.jpg"),
            )
        )
    return places


async def _fetch_google_places(
    api_key: str,
    hub_lat: float,
    hub_lng: float,
    hub_label: str,
    activities: List[str],
    food_preferences: List[str],
) -> List[VerifiedPlace]:
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "places.id,places.displayName,places.formattedAddress,"
            "places.location,places.priceLevel,places.googleMapsUri,places.primaryType"
        ),
    }

    queries = [
        ("cafe", f"cozy cafe coffee near {hub_label}"),
        ("activity", f"{' '.join(activities[:2]) or 'art gallery bookstore'} near {hub_label}"),
        ("dinner", f"{' '.join(food_preferences[:2]) or 'casual dinner'} restaurant near {hub_label}"),
    ]

    price_map = {
        "PRICE_LEVEL_FREE": 0,
        "PRICE_LEVEL_INEXPENSIVE": 450,
        "PRICE_LEVEL_MODERATE": 850,
        "PRICE_LEVEL_EXPENSIVE": 1600,
        "PRICE_LEVEL_VERY_EXPENSIVE": 2500,
    }

    collected: List[VerifiedPlace] = []
    seen_ids: set[str] = set()
    async with httpx.AsyncClient(timeout=12.0) as client:
        for category, text_query in queries:
            body = {
                "textQuery": text_query,
                "locationBias": {
                    "circle": {
                        "center": {"latitude": hub_lat, "longitude": hub_lng},
                        "radius": 5000.0,
                    }
                },
                "maxResultCount": 4,
            }
            resp = await client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
            for place in data.get("places", []):
                pid = place.get("id")
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                name = place.get("displayName", {}).get("text")
                address = place.get("formattedAddress")
                loc = place.get("location", {})
                if not name or not address:
                    continue
                collected.append(
                    VerifiedPlace(
                        venue_id=f"gplace_{pid}",
                        name=name,
                        address=address,
                        neighborhood=hub_label,
                        latitude=float(loc.get("latitude", hub_lat)),
                        longitude=float(loc.get("longitude", hub_lng)),
                        category=category,
                        estimated_cost_for_two_inr=price_map.get(place.get("priceLevel", ""), 600),
                        opening_hours="Verify live hours via Google Maps link",
                        open_hour=10,
                        close_hour=22,
                        tags=(category,),
                        maps_url=place.get("googleMapsUri") or _maps_search_url(name, address),
                        source="google_places",
                    )
                )
    return collected
