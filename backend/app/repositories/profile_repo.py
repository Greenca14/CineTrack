from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entry import Entry
from app.db.models.follow import Follow
from app.db.models.user import User


async def get_user_by_username(db: AsyncSession, username: str) -> User | None:
    return await db.scalar(select(User).where(User.username == username))


async def get_profile_counts(db: AsyncSession, user_id: str) -> dict[str, int]:
    followers = await db.scalar(
        select(func.count())
        .select_from(Follow)
        .where(Follow.followee_id == user_id)
    )
    following = await db.scalar(
        select(func.count())
        .select_from(Follow)
        .where(Follow.follower_id == user_id)
    )
    total_films = await db.scalar(
        select(func.count(distinct(Entry.film_id))).where(Entry.user_id == user_id)
    )
    return {
        "followers_count": followers or 0,
        "following_count": following or 0,
        "total_films": total_films or 0,
    }