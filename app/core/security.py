import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from jwt import InvalidTokenError
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return pwd_context.verify(password, hashed_password)


def create_access_token(sub: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": sub,
        "exp": expire,
        "type": "access",
    }
    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def decode_access_token(token: str) -> str | None:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except InvalidTokenError:
        return None

    if payload.get("type") != "access":
        return None

    return payload.get("sub")


def create_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    """SHA-256 do refresh token. O valor cru nunca é persistido no Redis."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def refresh_token_key_from_digest(digest: str) -> str:
    return f"refresh_token:{digest}"


def refresh_token_key(token: str) -> str:
    return refresh_token_key_from_digest(hash_refresh_token(token))


def user_refresh_tokens_key(user_id: str) -> str:
    return f"user_refresh_tokens:{user_id}"


decode_token = decode_access_token
