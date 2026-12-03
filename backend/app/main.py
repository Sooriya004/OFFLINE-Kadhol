from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import get_settings
from app.database.connection import Base, engine
from app.database.seed import seed_database_if_empty
from app.routers import (
    ai_match,
    auth,
    conversations,
    date_planner,
    discovery,
    friends,
    likes,
    matches,
    media,
    messages,
    profiles,
    reports,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("offline")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    Base.metadata.create_all(bind=engine)
    if not settings.is_sqlite:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE ai_interviews ADD COLUMN IF NOT EXISTS completed_at TIMESTAMPTZ"))
            conn.execute(text("ALTER TABLE weekly_ai_matches DROP CONSTRAINT IF EXISTS weekly_ai_matches_status_check"))
            conn.execute(
                text(
                    "ALTER TABLE weekly_ai_matches ADD CONSTRAINT weekly_ai_matches_status_check "
                    "CHECK (status IN ('active', 'connected', 'dismissed', 'passed'))"
                )
            )
    if settings.ENVIRONMENT != "test":
        seed_database_if_empty()
    logger.info(
        "OFFLINE API started (env=%s, places=%s, llm=%s)",
        settings.ENVIRONMENT,
        settings.active_places_provider,
        settings.active_llm_provider,
    )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="OFFLINE API",
        description="Less scrolling. More living. Intentional dating, AI wavelength matching, AI date planning, and offline activity discovery.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health", tags=["Health"])
    def health_check():
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "places_provider": settings.active_places_provider,
            "llm_provider": settings.active_llm_provider,
            "demo_mode": settings.active_places_provider == "demo_curated"
            or settings.active_llm_provider == "demo_rule_based",
        }

    api_prefix = "/api"
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(profiles.router, prefix=api_prefix)
    app.include_router(discovery.router, prefix=api_prefix)
    app.include_router(ai_match.router, prefix=api_prefix)
    app.include_router(likes.router, prefix=api_prefix)
    app.include_router(matches.router, prefix=api_prefix)
    app.include_router(conversations.router, prefix=api_prefix)
    app.include_router(messages.router, prefix=api_prefix)
    app.include_router(date_planner.router, prefix=api_prefix)
    app.include_router(friends.router, prefix=api_prefix)
    app.include_router(reports.router, prefix=api_prefix)
    app.include_router(media.router, prefix=api_prefix)

    return app


app = create_app()
