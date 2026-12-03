# OFFLINE — Less scrolling. More living.

**OFFLINE** is a dating-first social discovery platform designed to turn genuine mutual interest into real-world dates and shared local experiences — built for young professionals and adults aged **18+ everywhere**.

---

## 1. Product Overview

Traditional dating apps optimize for endless swiping, match hoarding, and chat fatigue. **OFFLINE** flips those incentives:

- **Discover** compatible people through two-layer profiles (Hinge-style vitals/lifestyle fields, hobbies, and prompts) with a **daily mindful note allowance** (`8/day`) and a capacity-aware weighted compatibility engine.
- **AI Wavelength Match** conducts a warm, conversational self-exploration interview powered by Gemini and introduces **1 free compatibility match per week** with specific reasons why you share the same frequency.
- **Connect** intentionally with focused chats (`3` conversation slots by default; pause or mutually wrap up with care).
- **Plan a Date** right inside every chat header using Gemini + OpenStreetMap (or Google Places) to find a fair midpoint between any two neighborhoods/cities within budget and let both people approve or refine the route.
- **Friends** offers a separate community activity board (sports, photo walks, café hopping, cycling, board games, concerts) that stays isolated from dating slots.

---

## 2. Problem Statement

> *"The biggest problem with online dating isn't finding people. It's turning mutual interest into real-world connections."*

Endless swipe decks reward shallow snap judgments, bloated match queues overwhelm attention, and open-ended texting loops rarely converge on an actual date. OFFLINE introduces deliberate friction where it helps (comment-only interest, 3-conversation cap) and removes friction where people get stuck (planning a realistic first meeting).

---

## 3. Product Philosophy

1. **Intentional interactions instead of meaningless swiping** — No silent heart or swipe-right buttons; every like attaches to a prompt, photo, or profile with a contextual note.
2. **Meaningful conversations instead of collecting matches** — Transactionally capped at 3 occupied conversation slots so attention stays human.
3. **Real-world experiences instead of endless online chatting** — Prominent **"Plan a date"** workflow inside every chat turns momentum into a concrete meeting plan.

---

## 4. Target Audience

- **Primary demographic:** Young professionals and students (adults aged **18+** strictly enforced at registration, profile schema, and PostgreSQL check constraints).
- **Global location support:** Works in any city or neighborhood via OpenStreetMap Nominatim geocoding + Overpass places (or Google Places in production), with privacy-conscious coordinate quantization (~1.1 km).

---

## 5. Core Features

- **Module A — Discover & Two-Layer Onboarding:** Layer 1 captures Hinge-style vitals/lifestyle fields (pronouns, height, hometown, education, languages, drinking, smoking, exercise, pets, family plans), up to 6 EXIF-stripped photos, interests, and prompts; Layer 2 offers the optional AI Wavelength conversation. Includes daily mindful note limits (`8/day`) and capacity-fair weighted compatibility ranking.
- **Module B — AI Wavelength Match:** Conversational self-exploration guide powered by Google Gemini (`gemini-2.5-flash`) producing a distilled personality portrait and 1 free weekly match recommendation with grounded compatibility reasons (7-day cooldown, tier-extensible).
- **Module C — Connect & Plan a Date:** Transactionally enforced conversation slots (`max_chat_slots = 3` default), real-time messaging via WebSocket, and an in-chat **AI Date Planner** computing midpoints anywhere in the world, grounding every stop against verified venue catalogs, and supporting mutual voting.
- **Module D — Friends:** Create and filter local community activity posts (`group` or `one_to_one`), send join requests with intro notes, manage participants, and isolate social meetups from dating slots.
- **Safety & Privacy:** Quantized neighborhood coordinates (~1.1 km precision, never exact home GPS), explicit opt-in location consent for date planning, EXIF stripping on photo uploads, block & report workflows, permanent account deletion, and dedicated Privacy Policy & Terms pages.

---

## 6. Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router v6, TanStack Query, Lucide React
- **Backend:** Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2.0, WebSockets
- **Database & Auth:** Supabase PostgreSQL (with SQLite zero-config local fallback), Supabase Auth / HS256 JWT + bcrypt, Supabase Storage / local sanitized storage, Supabase Realtime / FastAPI WebSocket
- **External Integrations:** Google Gemini API or OpenAI API (structured JSON itinerary composition), Google Maps / Places API (live venue retrieval), plus transparent **Demo Mode** fallbacks when API keys are omitted
- **Deployment Targets:** Vercel (Frontend), Render (Backend), Supabase (PostgreSQL, Auth, Storage, Realtime), GitHub

---

## 7. System Architecture

```mermaid
flowchart LR
    User["Mobile & Desktop Browser (React + Vite + Tailwind + TanStack Query)"]
    User -->|HTTPS REST + JWT| API["FastAPI Modular Monolith"]
    User -->|WebSocket / Realtime| RT["FastAPI WebSocket / Supabase Realtime"]

    subgraph Backend["Backend Modules (backend/app)"]
        API --> AuthR["Auth & Safety Routers"]
        API --> DiscR["Discover & Likes Routers"]
        API --> ConnR["Connect & Messaging Routers"]
        API --> PlanR["AI Date Planner Router"]
        API --> FrdR["Friends Activity Router"]

        ConnR --> CapSvc["ConversationService (Transactional 3-Slot Lock)"]
        PlanR --> PlacesSvc["PlacesService (Google Places / Curated Chennai Demo)"]
        PlanR --> ItinSvc["ItineraryService (Gemini / OpenAI / Grounded Validator)"]
        AuthR --> StoreSvc["StorageService (EXIF Strip + Supabase / Local)"]
    end

    CapSvc --> DB[("PostgreSQL (Supabase) / SQLite")]
    AuthR --> DB
    DiscR --> DB
    PlanR --> DB
    FrdR --> DB
    RT --> ConnR
```

---

## 8. Database Schema

Normalized PostgreSQL schema defined in [`supabase/migrations/001_initial_schema.sql`](supabase/migrations/001_initial_schema.sql) and SQLAlchemy ORM models in [`backend/app/database/models.py`](backend/app/database/models.py):

- `users` — Credentials, 18+ age verification flag, Terms/Privacy consent timestamps
- `profiles` — Display name, DOB, bio, gender, preference filters, quantized neighborhood coordinates, explicit `location_sharing_consent`
- `profile_photos`, `interests`, `user_interests`, `profile_prompts` — Rich editorial profile content
- `likes` — Mandatory contextual `comment`, `target_type` (`prompt` | `photo` | `profile`), `status` (`pending` | `accepted` | `declined`)
- `matches` — Canonical pair (`user1_id < user2_id`) preventing mirror duplicates
- `conversations` — 1:1 with match; `status` (`active` | `paused` | `closed`), `paused_by`, `close_requested_by`
- `messages` — Chronological messages with `message_type` (`text` | `date_plan_card` | `system`) and `read_at`
- `date_plans` & `date_plan_votes` — Versioned JSON itineraries with mutual approval tracking
- `activity_posts` & `activity_participants` — Isolated Friends module
- `blocks` & `reports` — Safety isolation and moderation records

PostgreSQL Row Level Security (RLS) policies and `updated_at` triggers are included in `supabase/migrations/001_initial_schema.sql`.

---

## 9. API Documentation

Once the backend server is running, interactive OpenAPI documentation is available at:

- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **Health Check:** `GET http://127.0.0.1:8000/api/health` (reports active `places_provider`, `llm_provider`, and whether Demo Mode is active)

---

## 10. Environment Variable Setup

Copy the example environment templates before running or deploying:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Key variables (no secrets are committed):

| Variable | Scope | Purpose |
| :--- | :--- | :--- |
| `DATABASE_URL` | Backend | Supabase PostgreSQL URI (`postgresql+psycopg://...`) or local SQLite default |
| `JWT_SECRET` | Backend | Secret used to sign/verify session JWTs |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET` | Backend | Optional Supabase Storage & Auth JWT verification |
| `GEMINI_API_KEY` or `OPENAI_API_KEY` | Backend | Optional LLM provider for AI date composition |
| `GOOGLE_MAPS_API_KEY` | Backend | Optional live Google Places venue search |
| `VITE_API_BASE_URL`, `VITE_WS_BASE_URL` | Frontend | Backend API/WebSocket endpoints (defaults to Vite `/api` proxy locally) |
| `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` | Frontend | Optional Supabase client configuration |

---

## 11. Local Development Instructions

### Prerequisites
- Python 3.10+
- Node.js 20+ & npm

### 1. Backend Setup & Run
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
On first startup (outside test mode), `seed_database_if_empty()` populates **10 fictional Chennai accounts**, incoming contextual likes, active conversations, a sample date plan, and 6 Friends activity posts.

### 2. Frontend Setup & Run
```bash
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173`.

### 3. Run Automated Tests
```bash
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
Tests cover 18+ age validation, profile privacy, comment-only likes, mutual matching, transactional 3-conversation cap, **concurrent activation race safety**, pause/close slot lifecycle, unmatched message protection, AI itinerary validation & mutual approval, Friends isolation, blocking/reporting, account deletion, and evaluator seed data.

---

## Evaluator Demo Credentials

All seeded demo accounts share password **`OfflineDemo2026!`** (and are also available via 1-click sign-in cards on `/login`):

| Account | Email | Neighborhood | What to explore |
| :--- | :--- | :--- | :--- |
| **Aarav Krishnan** *(recommended start)* | `aarav@offline.in` | Velachery | 2/3 chat slots occupied, 1 ready match (`Shruti`), 2 incoming notes (`Diya`, `Nithya`), proposed Date Plan v1 with `Meera`, mutual close request from `Ananya`, and hosted Badminton activity with pending join request |
| **Meera Sundaram** | `meera@offline.in` | Anna Nagar | Co-participant on Aarav's chat & Saturday date plan, plus incoming photography note from `Rohan` |
| **Ananya Iyer** | `ananya@offline.in` | Besant Nagar | ECR cycling host & pending mutual close flow |
| **Diya Venkatesh** | `diya@offline.in` | Adyar | Movie-prompt note sender & board-games participant |

---

## 12. Deployment Instructions

### Database (Supabase)
1. Create a Supabase project (`ap-south-1` Mumbai recommended for Chennai latency).
2. Run `supabase/migrations/001_initial_schema.sql` in the Supabase SQL Editor.
3. Create a public (or signed) storage bucket named `profile-photos`.
4. Copy the Session/Transaction Pooler PostgreSQL connection string into `DATABASE_URL`.

### Backend (Render)
1. Connect this GitHub repository to Render using `render.yaml` (`rootDir: backend`).
2. Set `DATABASE_URL`, `JWT_SECRET`, `FRONTEND_URL`, `CORS_ORIGINS`, and optional `SUPABASE_*`, `GEMINI_API_KEY`, and `GOOGLE_MAPS_API_KEY`.
3. Render builds `pip install -r requirements.txt` and starts `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

### Frontend (Vercel)
1. Import this repository in Vercel with Root Directory set to `frontend` (`frontend/vercel.json` handles SPA rewrites).
2. Set `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api` and `VITE_WS_BASE_URL=wss://<your-render-service>.onrender.com/api`.
3. Deploy.

---

## 13. AI Integration & Anti-Hallucination Design

- **Modular Providers:** `places_service.py` supports `GooglePlacesProvider` and `CuratedChennaiPlacesProvider`; `itinerary_service.py` supports `GeminiProvider`, `OpenAIProvider`, and `DeterministicDemoPlanner`.
- **Grounded Venue Verification:** Even when Gemini or OpenAI composes the itinerary, `_ground_and_validate_itinerary()` validates that every `venue_id` exists in the verified venue catalog returned by `places_service` and overwrites `venue_name`, `address`, `maps_url`, and `opening_hours` from the verified record. An LLM can never fabricate venue names, addresses, prices, or booking availability.
- **Transparent Demo Mode:** When `GOOGLE_MAPS_API_KEY` or `GEMINI_API_KEY`/`OPENAI_API_KEY` are unset, the backend sets `is_demo_mode: true`, `data_source: "demo_curated"`, and displays a clear notice in the UI rather than presenting curated data as live search results.

---

## 14. Known Limitations

- **Curated Demo Venue Hours & Pricing:** In Demo Mode (without live `GOOGLE_MAPS_API_KEY`), venue opening hours and per-couple cost estimates reflect curated baseline estimates and include Google Maps links so users can confirm live timings.
- **Local WebSocket vs Multi-Instance Pub/Sub:** Built-in FastAPI WebSockets work seamlessly on a single Render instance or local dev; multi-worker horizontal scaling would pair with Supabase Realtime or Redis pub/sub.
- **No Automated Bookings or Payments:** Per MVP scope, OFFLINE recommends venues without making restaurant reservations or processing payments.

---

## 15. Future Improvements

- Direct integration with Supabase Realtime Postgres Changes on `messages` and `date_plan_votes`.
- Chennai Metro route-aware commute time lookup (Green & Blue Line stations).
- Optional institutional/college `.edu` / workplace verification badges for extra trust.
- Post-date gentle check-in prompt ("Did you meet? How was the spot?") to improve venue recommendations.
