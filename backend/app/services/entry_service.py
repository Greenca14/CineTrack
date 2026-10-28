import csv
import io
from collections.abc import AsyncIterator
from datetime import date

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entry import Entry
from app.db.models.film import Film
from app.repositories.entry_repo import (
    get_entry,
    get_film_by_kinopoisk_id,
    list_entries,
    list_entries_for_export,
)
from app.schemas.entry import EntryCreate, EntryUpdate


class EntryNotFoundError(Exception):
    pass


class DuplicateEntryError(Exception):
    pass


async def create_entry(db: AsyncSession, user_id: str, data: EntryCreate) -> Entry:
    film_data = data.film
    film = await get_film_by_kinopoisk_id(db, film_data.kinopoisk_id)
    if film is None:
        film = Film(
            kinopoisk_id=film_data.kinopoisk_id,
            title=film_data.title,
            original_title=film_data.original_title,
            year=film_data.year,
            poster_path=film_data.poster_url,
            genres=film_data.genres,
            runtime=film_data.runtime,
            description=film_data.description,
            rating_kp=film_data.rating_kp,
            rating_imdb=film_data.rating_imdb,
        )
        db.add(film)
        await db.flush()

    entry = Entry(
        user_id=user_id,
        film_id=film.id,
        rating=data.rating,
        review=data.review,
        watched_at=data.watched_at,
        is_rewatch=data.is_rewatch,
    )
    db.add(entry)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise DuplicateEntryError from exc
    await db.refresh(entry)
    return entry


async def get_user_entries(
    db: AsyncSession,
    user_id: str,
    watched_from: date | None,
    watched_to: date | None,
    limit: int,
    offset: int,
) -> tuple[list[Entry], int]:
    return await list_entries(db, user_id, watched_from, watched_to, limit, offset)


def _spreadsheet_safe(value: object) -> object:
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return f"'{value}"
    return value


async def stream_user_entries_csv(
    db: AsyncSession,
    user_id: str,
    watched_from: date | None,
    watched_to: date | None,
    batch_size: int = 500,
) -> AsyncIterator[str]:
    header = [
        "kinopoisk_id",
        "title",
        "original_title",
        "year",
        "rating",
        "review",
        "watched_at",
        "is_rewatch",
        "genres",
    ]
    offset = 0
    while True:
        entries = await list_entries_for_export(
            db, user_id, watched_from, watched_to, batch_size, offset
        )
        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer)
        if offset == 0:
            writer.writerow(header)
        for entry in entries:
            film = entry.film
            writer.writerow(
                [
                    film.kinopoisk_id,
                    _spreadsheet_safe(film.title),
                    _spreadsheet_safe(film.original_title or ""),
                    film.year or "",
                    entry.rating if entry.rating is not None else "",
                    _spreadsheet_safe(entry.review or ""),
                    entry.watched_at.isoformat(),
                    entry.is_rewatch,
                    _spreadsheet_safe(", ".join(film.genres or [])),
                ]
            )
        chunk = buffer.getvalue()
        if chunk:
            yield chunk
        if len(entries) < batch_size:
            break
        offset += len(entries)


async def update_entry(
    db: AsyncSession, user_id: str, entry_id: str, data: EntryUpdate
) -> Entry:
    entry = await get_entry(db, user_id, entry_id)
    if entry is None:
        raise EntryNotFoundError

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise DuplicateEntryError from exc
    await db.refresh(entry)
    return entry


async def delete_entry(db: AsyncSession, user_id: str, entry_id: str) -> None:
    entry = await get_entry(db, user_id, entry_id)
    if entry is None:
        raise EntryNotFoundError
    await db.delete(entry)
    await db.commit()