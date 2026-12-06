from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entry import Entry
from app.db.models.film import Film


async def get_film_by_kinopoisk_id(db: AsyncSession, kinopoisk_id: int) -> Film | None:
    return await db.scalar(
        select(Film).where(Film.kinopoisk_id == kinopoisk_id)
    )


async def get_entry(
    db: AsyncSession, user_id: str, entry_id: str
) -> Entry | None:
    return await db.scalar(
        select(Entry).where(Entry.id == entry_id, Entry.user_id == user_id)
    )


async def list_entries(
    db: AsyncSession,
    user_id: str,
    watched_from: date | None,
    watched_to: date | None,
    limit: int,
    offset: int,
) -> tuple[list[Entry], int]:
    filters = [Entry.user_id == user_id]
    if watched_from is not None:
        filters.append(Entry.watched_at >= watched_from)
    if watched_to is not None:
        filters.append(Entry.watched_at <= watched_to)

    total = await db.scalar(
        select(func.count()).select_from(Entry).where(*filters)
    )
    entries = (
        await db.scalars(
            select(Entry)
            .where(*filters)
            .order_by(Entry.watched_at.desc(), Entry.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
    ).all()
    return list(entries), total or 0


async def list_entries_for_export(
    db: AsyncSession,
    user_id: str,
    watched_from: date | None,
    watched_to: date | None,
    limit: int,
    offset: int,
) -> list[Entry]:
    filters = [Entry.user_id == user_id]
    if watched_from is not None:
        filters.append(Entry.watched_at >= watched_from)
    if watched_to is not None:
        filters.append(Entry.watched_at <= watched_to)

    entries = await db.scalars(
        select(Entry)
        .where(*filters)
        .order_by(Entry.watched_at, Entry.created_at, Entry.id)
        .limit(limit)
        .offset(offset)
    )
    return list(entries.all())


async def list_existing_entry_keys(
    db: AsyncSession,
    user_id: str,
    film_ids: set[str],
    first_date: date,
    last_date: date,
) -> set[tuple[str, date]]:
    if not film_ids:
        return set()
    film_id_list = list(film_ids)
    existing_keys: set[tuple[str, date]] = set()
    for offset in range(0, len(film_id_list), 500):
        batch = film_id_list[offset : offset + 500]
        rows = await db.execute(
            select(Entry.film_id, Entry.watched_at).where(
                Entry.user_id == user_id,
                Entry.film_id.in_(batch),
                Entry.watched_at >= first_date,
                Entry.watched_at <= last_date,
            )
        )
        existing_keys.update(rows.all())
    return existing_keys