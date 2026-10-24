from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entry import Entry


async def get_user_entries_for_stats(db: AsyncSession, user_id: str) -> list[Entry]:
    entries = await db.scalars(
        select(Entry)
        .where(Entry.user_id == user_id)
        .order_by(Entry.watched_at)
    )
    return list(entries.all())