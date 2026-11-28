import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from redis.exceptions import RedisError
from sqlmodel import Session, select
from app.core.config import settings
from app.core.audit import dispatch_audit_log
from app.core.database import get_session
from app.core.rate_limit import (
    LOGIN_LIMIT,
    REGISTER_LIMIT,
    RedisRateLimiter,
    enforce_rate_limit,
)
from app.core.redis import get_redis
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    hash_password,
    refresh_token_key,
    user_refresh_tokens_key,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import LogoutRequest, RefreshRequest, TokenResponse
from app.schemas.user import UserCreate, UserOut


router = APIRouter(prefix="/auth", tags=["auth"])


def store_refresh_token(redis_client, user_id: str, token: str):
    key = refresh_token_key(token)
    user_key = user_refresh_tokens_key(user_id)

    redis_client.set(
        key,
        user_id,
        ex=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
    )
    redis_client.sadd(user_key, token)
    redis_client.expire(
        user_key,
        settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
    )


def revoke_refresh_token(redis_client, token: str):
    key = refresh_token_key(token)
    user_id = redis_client.get(key)

    if user_id:
        redis_client.srem(user_refresh_tokens_key(user_id), token)

    redis_client.delete(key)


def revoke_all_refresh_tokens(redis_client, user_id: str):
    user_key = user_refresh_tokens_key(user_id)
    tokens = redis_client.smembers(user_key)

    for token in tokens:
        redis_client.delete(refresh_token_key(token))

    redis_client.delete(user_key)


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserCreate,
    request: Request,
    session: Session = Depends(get_session),
):
    limiter = RedisRateLimiter(get_redis())
    enforce_rate_limit(request, limiter, REGISTER_LIMIT)

    existing_user = session.exec(
        select(User).where(User.email == payload.email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    dispatch_audit_log(
        "register_success",
        str(user.id),
        user.email,
        f"ip={request.client.host if request.client else 'unknown'}",
    )

    return user


@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
):
    limiter = RedisRateLimiter(get_redis())
    enforce_rate_limit(request, limiter, LOGIN_LIMIT)

    user = session.exec(
        select(User).where(User.email == form_data.username)
    ).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        dispatch_audit_log(
            "login_failed",
            "anonymous",
            form_data.username,
            f"ip={request.client.host if request.client else 'unknown'}",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    redis_client = get_redis()
    refresh_token = create_refresh_token()

    try:
        store_refresh_token(redis_client, str(user.id), refresh_token)
    except RedisError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        )

    access_token = create_access_token(str(user.id))

    dispatch_audit_log(
        "login_success",
        str(user.id),
        user.email,
        f"ip={request.client.host if request.client else 'unknown'}",
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    payload: RefreshRequest,
    session: Session = Depends(get_session),
):
    redis_client = get_redis()
    key = refresh_token_key(payload.refresh_token)

    try:
        user_id = redis_client.get(key)
    except RedisError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        )

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user = session.get(User, user_id)

    if not user:
        revoke_refresh_token(redis_client, payload.refresh_token)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    revoke_refresh_token(redis_client, payload.refresh_token)

    new_refresh_token = create_refresh_token()

    try:
        store_refresh_token(redis_client, str(user.id), new_refresh_token)
    except RedisError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        )

    access_token = create_access_token(str(user.id))

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: LogoutRequest):
    redis_client = get_redis()

    try:
        revoke_refresh_token(redis_client, payload.refresh_token)
    except RedisError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        )

    return None


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


@router.get("/me", response_model=UserOut)
def read_current_user(
    token: str = Depends(oauth2_scheme),
    session: Session = Depends(get_session),
):
    user_id = decode_access_token(token)

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    try:
        user_uuid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )

    user = session.get(User, user_uuid)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return user