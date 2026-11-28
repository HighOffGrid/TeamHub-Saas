import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from redis.exceptions import RedisError
from sqlmodel import Session, select

from app.core.audit import dispatch_audit_log
from app.core.database import get_session
from app.core.rate_limit import (
    LOGIN_LIMIT,
    REFRESH_LIMIT,
    REGISTER_LIMIT,
    RedisRateLimiter,
    enforce_rate_limit,
    get_client_identifier,
)
from app.core.redis import get_redis
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import LogoutRequest, RefreshRequest, TokenResponse
from app.schemas.user import UserCreate, UserOut
from app.services.token_store import (
    consume_refresh_token,
    revoke_all_refresh_tokens,
    revoke_refresh_token,
    store_refresh_token,
)

__all__ = [
    "router",
    "store_refresh_token",
    "revoke_refresh_token",
    "revoke_all_refresh_tokens",
]

router = APIRouter(prefix="/auth", tags=["auth"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

AUTH_UNAVAILABLE = HTTPException(
    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
    detail="Authentication service unavailable",
)
INVALID_REFRESH = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid refresh token",
)


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserCreate,
    request: Request,
    session: Session = Depends(get_session),
):
    enforce_rate_limit(request, RedisRateLimiter(get_redis()), REGISTER_LIMIT)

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
        f"ip={get_client_identifier(request)}",
    )

    return user


@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
):
    redis_client = get_redis()
    enforce_rate_limit(request, RedisRateLimiter(redis_client), LOGIN_LIMIT)

    client_ip = get_client_identifier(request)

    user = session.exec(
        select(User).where(User.email == form_data.username)
    ).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        dispatch_audit_log(
            "login_failed",
            "anonymous",
            form_data.username,
            f"ip={client_ip}",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    refresh_token = create_refresh_token()

    try:
        store_refresh_token(redis_client, str(user.id), refresh_token)
    except RedisError:
        raise AUTH_UNAVAILABLE

    dispatch_audit_log(
        "login_success",
        str(user.id),
        user.email,
        f"ip={client_ip}",
    )

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=refresh_token,
        token_type="bearer",
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    payload: RefreshRequest,
    request: Request,
    session: Session = Depends(get_session),
):
    redis_client = get_redis()
    enforce_rate_limit(request, RedisRateLimiter(redis_client), REFRESH_LIMIT)

    try:
        user_id = consume_refresh_token(redis_client, payload.refresh_token)
    except RedisError:
        raise AUTH_UNAVAILABLE

    if not user_id:
        raise INVALID_REFRESH

    user = session.get(User, user_id)

    if not user:
        raise INVALID_REFRESH

    new_refresh_token = create_refresh_token()

    try:
        store_refresh_token(redis_client, str(user.id), new_refresh_token)
    except RedisError:
        raise AUTH_UNAVAILABLE

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=new_refresh_token,
        token_type="bearer",
    )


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
        uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )

    user = session.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: LogoutRequest):
    try:
        revoke_refresh_token(get_redis(), payload.refresh_token)
    except RedisError:
        raise AUTH_UNAVAILABLE

    return None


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