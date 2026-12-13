import hashlib
import logging
import time
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import CurrentUser, get_redis
from app.core.security import create_token, decode_token
from app.db.session import get_db
from app.repositories.user_repo import get_user_by_id
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app.services.auth_service import (
    DuplicateUserError,
    InvalidCredentialsError,
    authenticate_user,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["auth"])
DbSession = Annotated[AsyncSession, Depends(get_db)]
RedisClient = Annotated[Redis, Depends(get_redis)]
REFRESH_COOKIE_NAME = "refresh_token"
logger = logging.getLogger(__name__)


def _refresh_cookie_options() -> dict:
    secure = settings.REFRESH_COOKIE_SECURE
    if secure is None:
        secure = not settings.DEBUG
    return {
        "key": REFRESH_COOKIE_NAME,
        "httponly": True,
        "secure": secure,
        "samesite": "lax",
        # Must match the public API prefix. Behind Nginx the auth routes are
        # served from /api/auth/*, so a cookie with Path=/auth is never sent.
        "path": "/api/auth",
        "max_age": settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
    }


def _set_refresh_cookie(response: Response, user_id: str) -> None:
    token = create_token(
        user_id,
        "refresh",
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    response.set_cookie(value=token, **_refresh_cookie_options())


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/api/auth",
        secure=bool(_refresh_cookie_options()["secure"]),
        httponly=True,
        samesite="lax",
    )


def _blacklist_key(token: str, payload: dict) -> str:
    token_id = payload.get("jti")
    if not token_id:
        token_id = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return f"auth:blacklist:refresh:{token_id}"


async def _revoke_refresh_token(
    redis: Redis,
    token: str,
    payload: dict,
    *,
    only_if_unused: bool = False,
) -> bool:
    expires_at = payload.get("exp")
    ttl = int(float(expires_at) - time.time()) if expires_at else 0
    if ttl <= 0:
        return False
    if only_if_unused:
        return bool(
            await redis.set(
                _blacklist_key(token, payload), "1", ex=ttl, nx=True
            )
        )
    await redis.set(_blacklist_key(token, payload), "1", ex=ttl)
    return True


async def _is_refresh_token_revoked(
    redis: Redis, token: str, payload: dict
) -> bool:
    return bool(await redis.exists(_blacklist_key(token, payload)))


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, db: DbSession) -> UserPublic:
    try:
        return await register_user(db, data)
    except DuplicateUserError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username is already registered",
        ) from exc


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, response: Response, db: DbSession) -> TokenResponse:
    try:
        user = await authenticate_user(db, data.email, data.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    _set_refresh_cookie(response, str(user.id))
    return TokenResponse(
        access_token=create_token(
            str(user.id),
            "access",
            timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        )
    )


@router.post("/token", response_model=TokenResponse)
async def swagger_login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
) -> TokenResponse:
    """OAuth2 password-flow login used by the Swagger UI "Authorize" dialog.

    Swagger sends ``application/x-www-form-urlencoded`` with ``username`` and
    ``password``; here ``username`` is the account e-mail.
    """
    try:
        user = await authenticate_user(
            db, form_data.username.strip().lower(), form_data.password
        )
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return TokenResponse(
        access_token=create_token(
            str(user.id),
            "access",
            timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        )
    )


@router.get("/me", response_model=UserPublic)
async def read_current_user(current_user: CurrentUser) -> UserPublic:
    """Return the account behind the access token."""
    return UserPublic(
        id=str(current_user.id),
        email=current_user.email,
        username=current_user.username,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: Request,
    response: Response,
    db: DbSession,
    redis: RedisClient,
) -> TokenResponse:
    token = request.cookies.get(REFRESH_COOKIE_NAME)
    try:
        payload = decode_token(token or "")
        user_id = payload.get("sub")
        if payload.get("type") != "refresh" or not user_id:
            raise JWTError("Invalid refresh token")
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        ) from exc

    try:
        revoked = await _is_refresh_token_revoked(redis, token, payload)
    except RedisError as exc:
        if not settings.ALLOW_DEGRADED_AUTH_STORE:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Token service is temporarily unavailable",
            ) from exc
        logger.warning(
            "Refresh token revocation check skipped (Redis unavailable): %s",
            type(exc).__name__,
        )
        revoked = False
    if revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user = await get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    try:
        token_consumed = await _revoke_refresh_token(
            redis, token, payload, only_if_unused=True
        )
    except RedisError as exc:
        if not settings.ALLOW_DEGRADED_AUTH_STORE:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Token service is temporarily unavailable",
            ) from exc
        logger.warning(
            "Refresh token rotation skipped (Redis unavailable): %s",
            type(exc).__name__,
        )
        token_consumed = True
    if not token_consumed:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    _set_refresh_cookie(response, str(user.id))
    return TokenResponse(
        access_token=create_token(
            str(user.id),
            "access",
            timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        )
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    redis: RedisClient,
) -> Response:
    token = request.cookies.get(REFRESH_COOKIE_NAME)
    if token:
        try:
            payload = decode_token(token)
        except JWTError:
            payload = None

        if payload is not None and payload.get("type") == "refresh":
            try:
                await _revoke_refresh_token(redis, token, payload)
            except RedisError as exc:
                logger.warning(
                    "Refresh token revocation failed during logout: %s",
                    type(exc).__name__,
                )

    _clear_refresh_cookie(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response