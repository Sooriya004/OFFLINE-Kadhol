from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.core.config import get_settings

router = APIRouter(prefix="/media", tags=["Media"])


def _safe_resolve(base_dir: Path, filename: str) -> Path:
    candidate = (base_dir / filename).resolve()
    if candidate.parent != base_dir.resolve() or not candidate.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media file not found.")
    return candidate


@router.get("/uploads/{filename}")
def serve_uploaded_media(filename: str):
    settings = get_settings()
    path = _safe_resolve(settings.UPLOAD_DIR, filename)
    return FileResponse(path)


@router.get("/seed/{filename}")
def serve_seed_media(filename: str):
    settings = get_settings()
    path = _safe_resolve(settings.SEED_ASSETS_DIR, filename)
    return FileResponse(path)
