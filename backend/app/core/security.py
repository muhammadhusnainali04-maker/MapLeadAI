import base64
import hashlib
import hmac
import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import jwt

from app.core.config import get_settings

logger = logging.getLogger(__name__)
SESSION_COOKIE = "maplead_session"
_N, _R, _P = 2**14, 8, 1  # scrypt cost


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    b64 = lambda b: base64.b64encode(b).decode()  # noqa: E731
    return f"scrypt${_N}${_R}${_P}${b64(salt)}${b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, expected = stored.split("$")
        digest = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt),
                                n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(digest, base64.b64decode(expected))
    except (ValueError, TypeError):
        return False


DUMMY_HASH = hash_password("not-a-real-password")  # used so unknown emails take equally long


@lru_cache
def _secret() -> str:
    key = get_settings().secret_key
    if key:
        return key
    logger.warning("SECRET_KEY is not set. Using a temporary key: everyone is signed out when the server restarts.")
    return secrets.token_urlsafe(48)


def create_token(user_id: int, token_version: int) -> str:
    now = datetime.now(timezone.utc)
    claims = {"sub": str(user_id), "tv": token_version, "iat": now,
              "exp": now + timedelta(hours=get_settings().access_token_hours)}
    return jwt.encode(claims, _secret(), algorithm="HS256")


def decode_token(token: str) -> tuple[int, int] | None:
    try:
        claims = jwt.decode(token, _secret(), algorithms=["HS256"], options={"require": ["exp", "sub"]})
        return int(claims["sub"]), int(claims.get("tv", 0))
    except (jwt.PyJWTError, ValueError, KeyError):
        return None
