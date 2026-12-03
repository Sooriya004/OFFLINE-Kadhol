from io import BytesIO
from pathlib import Path
import uuid

from fastapi import HTTPException, UploadFile, status
import httpx
from PIL import Image, ImageOps

from app.core.config import get_settings

ALLOWED_MIME_TYPES = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}


class StorageService:
    """
    Validates uploaded photos, strips EXIF metadata (including GPS coordinates) for privacy,
    and uploads either to Supabase Storage (when configured) or local disk.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def _sanitize_image(self, raw_bytes: bytes) -> tuple[bytes, str, str]:
        max_bytes = self.settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if len(raw_bytes) == 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
        if len(raw_bytes) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Image exceeds maximum size of {self.settings.MAX_UPLOAD_SIZE_MB} MB.",
            )

        try:
            with Image.open(BytesIO(raw_bytes)) as img:
                fmt = (img.format or "").upper()
                if fmt not in ("JPEG", "PNG", "WEBP"):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Unsupported image format. Please upload a JPEG, PNG, or WebP photo.",
                    )
                # Normalize orientation from EXIF, then re-encode cleanly without EXIF/GPS metadata
                transposed = ImageOps.exif_transpose(img)
                if transposed.mode not in ("RGB", "RGBA"):
                    transposed = transposed.convert("RGB")
                elif fmt == "JPEG" and transposed.mode == "RGBA":
                    transposed = transposed.convert("RGB")

                transposed.thumbnail((1400, 1400))
                out = BytesIO()
                target_ext = "webp" if fmt == "WEBP" else ("png" if fmt == "PNG" else "jpg")
                save_fmt = "WEBP" if target_ext == "webp" else ("PNG" if target_ext == "png" else "JPEG")
                save_kwargs = {"quality": 86, "optimize": True} if save_fmt in ("JPEG", "WEBP") else {"optimize": True}
                transposed.save(out, format=save_fmt, **save_kwargs)
                mime = "image/webp" if target_ext == "webp" else ("image/png" if target_ext == "png" else "image/jpeg")
                return out.getvalue(), target_ext, mime
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or corrupted image file.",
            )

    async def save_profile_photo(self, user_id: str, file: UploadFile) -> str:
        if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only JPEG, PNG, and WebP images are permitted.",
            )

        raw_bytes = await file.read()
        clean_bytes, ext, mime = self._sanitize_image(raw_bytes)
        filename = f"user_{user_id}_{uuid.uuid4().hex}.{ext}"

        if self.settings.is_supabase_storage_configured:
            object_path = f"{user_id}/{filename}"
            upload_url = (
                f"{self.settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/"
                f"{self.settings.SUPABASE_STORAGE_BUCKET}/{object_path}"
            )
            headers = {
                "Authorization": f"Bearer {self.settings.SUPABASE_SERVICE_ROLE_KEY}",
                "apikey": self.settings.SUPABASE_SERVICE_ROLE_KEY,
                "Content-Type": mime,
                "x-upsert": "true",
            }
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(upload_url, headers=headers, content=clean_bytes)
                if resp.status_code in (200, 201):
                    return (
                        f"{self.settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/public/"
                        f"{self.settings.SUPABASE_STORAGE_BUCKET}/{object_path}"
                    )

        target_path: Path = self.settings.UPLOAD_DIR / filename
        target_path.write_bytes(clean_bytes)
        return f"/api/media/uploads/{filename}"

    def delete_local_if_applicable(self, storage_path: str) -> None:
        if storage_path.startswith("/api/media/uploads/"):
            filename = storage_path.split("/api/media/uploads/")[-1]
            candidate = (self.settings.UPLOAD_DIR / filename).resolve()
            if candidate.parent == self.settings.UPLOAD_DIR.resolve() and candidate.exists():
                candidate.unlink()
