# OFFLINE — Implementation Checklist & Architecture Plan

## Phase 1: Architecture & Readiness
- [x] Inspect workspace (`d:\kadhol` initialized cleanly) and verify runtimes (Python 3.10, Node 22, npm 10, Git)
- [x] Identify external API credentials & demo-mode boundaries (`backend/.env.example`, `frontend/.env.example`, `.env.example`)
- [x] Initialize `.gitignore`, `.env.example`, and deployment manifests (`frontend/vercel.json`, `render.yaml`, `backend/Dockerfile`)

## Phase 2: Foundation (Backend, Database, Auth)
- [x] FastAPI modular monolith structure (`core/`, `database/`, `schemas/`, `routers/`, `services/`, `tests/`)
- [x] Normalized SQLAlchemy models + PostgreSQL SQL migrations with Supabase RLS policies (`supabase/migrations/001_initial_schema.sql`)
- [x] Auth endpoints (register with 18+ DOB & DPDP consent verification, login, current user, delete account)
- [x] Secure media upload service (EXIF GPS stripping, magic-byte & size validation, Supabase Storage adapter + local fallback)
- [x] Sliding-window rate limiting & privacy quantization

## Phase 3: Core Modules
- [x] **Module A — Discover**: Profile creation/editing, multi-photo gallery, prompts, interests, age/distance preferences, compatible discovery feed, contextual comment-based likes, incoming interest accept/decline, mutual match creation
- [x] **Module B — Connect**: Transactional 3-conversation cap (`active` + `paused` occupy slots; `closed` releases slots), mutual close flow, pause/resume, real-time chat (WebSocket + Supabase Realtime client support), read receipts, block & report enforcement
- [x] **Module C — Plan a Date (Flagship AI)**: Midpoint neighborhood calculation, places retrieval (`GooglePlacesProvider` / `CuratedChennaiPlacesProvider`), budget/hours/travel filtering, structured Pydantic itinerary generation (`GeminiProvider` / `OpenAIProvider` / `DeterministicDemoPlanner`) with strict venue-grounding validation, mutual approve/revision voting
- [x] **Module D — Friends**: Activity post feed, filters (area, activity type, format), create post, request to join, creator accept/reject, leave activity, strict separation from romantic conversations

## Phase 4: Editorial Frontend (Mobile-First + Desktop)
- [x] Warm neutral editorial design system (`Fraunces` + `Plus Jakarta Sans`, warm paper `#FAF7F2`, charcoal `#1C1917`, terracotta `#C85A3F`, sage `#3F6251`)
- [x] All 18 required screens + Privacy (`/privacy`) & Terms (`/terms`) pages (India DPDP Act 2023 aligned)
- [x] Responsive bottom navigation (mobile) & editorial sidebar (desktop)
- [x] Seed portraits generated locally in `backend/seed_assets/` (zero broken external URLs)

## Phase 5: Verification, Seed Data & Documentation
- [x] Seed script with 10 realistic Chennai accounts, photos, incoming comment-likes, matches, conversations, date plans, and 6 Friends activity posts
- [x] Comprehensive pytest suite (`9 passed`) covering all 14 mandatory test areas + concurrency test for 3-conversation limit
- [x] Frontend production build (`tsc -b && vite build` clean)
- [x] Live HTTP + WebSocket proxy verification across Vite (`:5173`) and FastAPI (`:8000`)
- [ ] Chrome DevTools visual browser walkthrough (blocked: Chrome remote debugging port not enabled in user environment)
- [x] Comprehensive `README.md` with Mermaid architecture diagram, schema overview, evaluator credentials, and deployment guide
