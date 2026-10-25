from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.follow import Follow
from app.db.models.user import User


async def get_user_by_username(db: AsyncSession, username: str) -> User | None:
    return await db.scalar(select(User).where(User.username == username))


async def get_follow(
    db: AsyncSession, follower_id: str, followee_id: str
) -> Follow | None:
    return await db.scalar(
        select(Follow).where(
            Follow.follower_id == follower_id,
            Follow.followee_id == followee_id,
        )
    )


async def add_follow(db: AsyncSession, follower_id: str, followee_id: str) -> Follow:
    follow = Follow(follower_id=follower_id, followee_id=followee_id)
    db.add(follow)
    await db.flush()
    return follow