from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.follow import Follow
from app.repositories.follow_repo import (
    add_follow,
    get_follow,
    get_user_by_username,
)


class FollowTargetNotFoundError(Exception):
    pass


class SelfFollowError(Exception):
    pass


class FollowAlreadyExistsError(Exception):
    pass


class FollowNotFoundError(Exception):
    pass


async def follow_user(
    db: AsyncSession, follower_id: str, username: str
) -> Follow:
    target = await get_user_by_username(db, username)
    if target is None:
        raise FollowTargetNotFoundError
    followee_id = str(target.id)
    if follower_id == followee_id:
        raise SelfFollowError
    if await get_follow(db, follower_id, followee_id) is not None:
        raise FollowAlreadyExistsError

    try:
        follow = await add_follow(db, follower_id, followee_id)
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise FollowAlreadyExistsError from exc
    await db.refresh(follow)
    return follow


async def is_following_user(
    db: AsyncSession, follower_id: str, username: str
) -> bool:
    target = await get_user_by_username(db, username)
    if target is None:
        raise FollowTargetNotFoundError
    return await get_follow(db, follower_id, str(target.id)) is not None


async def unfollow_user(
    db: AsyncSession, follower_id: str, username: str
) -> None:
    target = await get_user_by_username(db, username)
    if target is None:
        raise FollowTargetNotFoundError
    follow = await get_follow(db, follower_id, str(target.id))
    if follow is None:
        raise FollowNotFoundError
    await db.delete(follow)
    await db.commit()