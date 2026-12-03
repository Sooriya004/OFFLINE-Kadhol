from datetime import date, datetime, timedelta, timezone
import hashlib
import math
from typing import Any, Dict, Optional

import bcrypt
import jwt

from app.core.config import get_settings


def _normalize_password_bytes(password: str) -> bytes:
    """Pre-hash with SHA-256 hex digest so bcrypt never silently truncates >72-byte inputs."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest().encode("utf-8")


def hash_password(password: str) -> str:
    hashed = bcrypt.hashpw(_normalize_password_bytes(password), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(_normalize_password_bytes(plain_password), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_access_token(user_id: str, email: str, expires_delta: Optional[timedelta] = None) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload: Dict[str, Any] = {
        "sub": user_id,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "iss": "offline-api",
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Dict[str, Any]:
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            options={"verify_aud": False},
        )
    except jwt.PyJWTError as local_err:
        if settings.SUPABASE_JWT_SECRET:
            try:
                return jwt.decode(
                    token,
                    settings.SUPABASE_JWT_SECRET,
                    algorithms=["HS256"],
                    audience="authenticated",
                )
            except jwt.PyJWTError:
                pass
        raise local_err


def calculate_age(dob: date, today: Optional[date] = None) -> int:
    ref = today or datetime.now(timezone.utc).date()
    return ref.year - dob.year - ((ref.month, ref.day) < (dob.month, dob.day))


def is_adult(dob: date) -> bool:
    return calculate_age(dob) >= 18


def quantize_coordinates(lat: Optional[float], lng: Optional[float]) -> tuple[Optional[float], Optional[float]]:
    """
    Privacy protection: round coordinates to ~1.1 km neighborhood precision (2 decimal places)
    so exact home locations are never stored or exposed through APIs.
    """
    if lat is None or lng is None:
        return None, None
    return round(float(lat), 2), round(float(lng), 2)


def haversine_km(lat1: Optional[float], lon1: Optional[float], lat2: Optional[float], lon2: Optional[float]) -> Optional[float]:
    if None in (lat1, lon1, lat2, lon2):
        return None
    r = 6371.0
    p1 = math.radians(lat1)  # type: ignore[arg-type]
    p2 = math.radians(lat2)  # type: ignore[arg-type]
    dp = math.radians(lat2 - lat1)  # type: ignore[operator]
    dl = math.radians(lon2 - lon1)  # type: ignore[operator]
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)
