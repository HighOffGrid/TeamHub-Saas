import hashlib
import time
from dataclasses import dataclass

from fastapi import HTTPException, Request, status
from redis.exceptions import RedisError

from app.core.config import settings


@dataclass
class RateLimitPolicy:
    name: str
    limit: int
    window_seconds: int


REGISTER_LIMIT = RateLimitPolicy(name="register", limit=3, window_seconds=60)
LOGIN_LIMIT = RateLimitPolicy(name="login", limit=5, window_seconds=60)
REFRESH_LIMIT = RateLimitPolicy(name="refresh", limit=30, window_seconds=60)


class RedisRateLimiter:
    def __init__(self, redis_client):
        self.redis = redis_client

    def _key(self, policy: RateLimitPolicy, identifier: str) -> str:
        bucket = int(time.time() // policy.window_seconds)
        return f"ratelimit:{policy.name}:{identifier}:{bucket}"

    def hit(self, policy: RateLimitPolicy, identifier: str):
        key = self._key(policy, identifier)
        try:
            pipe = self.redis.pipeline(transaction=True)
            pipe.incr(key)
            pipe.expire(key, policy.window_seconds)
            count, _ = pipe.execute()
            ttl = self.redis.ttl(key)
            return count, max(ttl, 0)
        except Exception:
            # Fail-open: se o Redis cair, permite a requisição
            return 0, 0


def get_client_identifier(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        # Pega apenas o primeiro IP (o cliente real, adicionado pelo proxy reverso)
        client_ip = forwarded_for.split(",")[0].strip()
    else:
        client_ip = request.client.host if request.client else "unknown"
    return client_ip


def enforce_rate_limit(
    request: Request,
    limiter: RedisRateLimiter,
    policy: RateLimitPolicy,
):
    if not settings.RATE_LIMIT_ENABLED:
        return

    identifier = get_client_identifier(request)

    try:
        count, ttl = limiter.hit(policy, identifier)
    except RedisError as err:
        if settings.RATE_LIMIT_FAIL_OPEN:
            return
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Rate limit service unavailable",
        ) from err

    if count > policy.limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "message": "Rate limit exceeded",
                "policy": policy.name,
                "retry_after": ttl,
            },
        )


LOGIN_ACCOUNT_LIMIT = RateLimitPolicy(
    name="login_account",
    limit=10,
    window_seconds=900,
)


def _login_account_key(email: str) -> str:
    normalized = email.strip().lower()
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return f"login_attempts:{digest}"


class LoginAttemptTracker:
    def __init__(self, redis_client):
        self.redis = redis_client

    def enforce(self, email: str):
        count = self.redis.get(_login_account_key(email))

        if count and int(count) >= LOGIN_ACCOUNT_LIMIT.limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "message": "Too many failed login attempts",
                    "policy": LOGIN_ACCOUNT_LIMIT.name,
                    "retry_after": LOGIN_ACCOUNT_LIMIT.window_seconds,
                },
            )

    def record_failure(self, email: str) -> int:
        key = _login_account_key(email)
        count = self.redis.incr(key)

        if count == 1:
            self.redis.expire(key, LOGIN_ACCOUNT_LIMIT.window_seconds)

        return count

    def reset(self, email: str):
        self.redis.delete(_login_account_key(email))


def enforce_login_account_limit(
    tracker: LoginAttemptTracker,
    email: str,
):
    if not settings.RATE_LIMIT_ENABLED:
        return

    try:
        tracker.enforce(email)
    except RedisError as err:
        if settings.RATE_LIMIT_FAIL_OPEN:
            return

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Rate limit service unavailable",
        ) from err
