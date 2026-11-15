from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import CurrentUser
from app.db.models.follow import Follow
from app.db.session import get_db
from app.schemas.social import FeedResponse, FollowResponse, FollowStatus
from app.services.feed_service import get_feed
from app.services.follow_service import (
    FollowAlreadyExistsError,
    FollowNotFoundError,
    FollowTargetNotFoundError,
    SelfFollowError,
    follow_user,
    is_following_user,
    unfollow_user,
)

router = APIRouter(tags=["social"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get(
    "/users/{username}/follow",
    response_model=FollowStatus,
)
async def read_follow_status(
    username: str,
    current_user: CurrentUser,
    db: DbSession,
) -> FollowStatus:
    try:
        is_following = await is_following_user(
            db, str(current_user.id), username
        )
    except FollowTargetNotFoundError as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    return FollowStatus(username=username, is_following=is_following)


@router.post(
    "/users/{username}/follow",
    response_model=FollowResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_follow(
    username: str,
    current_user: CurrentUser,
    db: DbSession,
) -> FollowResponse:
    try:
        follow: Follow = await follow_user(db, str(current_user.id), username)
    except FollowTargetNotFoundError as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    except SelfFollowError as exc:
        raise HTTPException(status_code=400, detail="Cannot follow yourself") from exc
    except FollowAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail="Already following this user") from exc
    return FollowResponse(username=username, created_at=follow.created_at)


@router.delete("/users/{username}/follow", status_code=status.HTTP_204_NO_CONTENT)
async def remove_follow(
    username: str,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    try:
        await unfollow_user(db, str(current_user.id), username)
    except FollowTargetNotFoundError as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    except FollowNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Follow relationship not found") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/feed", response_model=FeedResponse)
async def read_feed(
    current_user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> FeedResponse:
    return await get_feed(db, str(current_user.id), limit, offset)