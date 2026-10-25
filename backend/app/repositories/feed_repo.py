from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entry import Entry
from app.db.models.follow import Follow
from app.db.models.user import User


async def list_followed_entries(
    db: AsyncSession, user_id: str, limit: int, offset: int
) -> list[tuple[Entry, str]]:
    followed_user_ids = select(Follow.followee_id).where(
        Follow.follower_id == user_id
    )
    rows = await db.execute(
        select(Entry, User.username)
        .join(User, User.id == Entry.user_id)
        .where(Entry.user_id.in_(followed_user_ids))
        .order_by(Entry.watched_at.desc(), Entry.created_at.desc(), Entry.id)
        .limit(limit)
        .offset(offset)
    )
    return [(entry, username) for entry, username in rows.all()]