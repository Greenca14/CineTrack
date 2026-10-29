from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entry import Entry
from app.db.models.film import Film


async def get_year_entries(
    db: AsyncSession, user_id: str, year: int
) -> list[tuple[Entry, Film]]:
    start = date(year, 1, 1)
    end = date(year + 1, 1, 1)
    rows = await db.execute(
        select(Entry, Film)
        .join(Film, Film.id == Entry.film_id)
        .where(
            Entry.user_id == user_id,
            Entry.watched_at >= start,
            Entry.watched_at < end,
        )
        .order_by(Entry.watched_at, Entry.created_at, Entry.id)
    )
    return list(rows.all())


async def get_year_summary_values(
    db: AsyncSession, user_id: str, year: int
) -> tuple[int, int, float | None, int]:
    start = date(year, 1, 1)
    end = date(year + 1, 1, 1)
    row = await db.execute(
        select(
            func.count(Entry.id),
            func.count(func.distinct(Entry.film_id)),
            func.avg(Entry.rating),
            func.coalesce(func.sum(Film.runtime), 0),
        )
        .join(Film, Film.id == Entry.film_id)
        .where(
            Entry.user_id == user_id,
            Entry.watched_at >= start,
            Entry.watched_at < end,
        )
    )
    total_views, total_films, average_rating, total_minutes = row.one()
    return (
        total_views,
        total_films,
        float(average_rating) if average_rating is not None else None,
        total_minutes,
    )