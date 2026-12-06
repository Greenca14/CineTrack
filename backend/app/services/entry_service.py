import csv
import io
from collections.abc import AsyncIterator
from dataclasses import dataclass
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
    list_existing_entry_keys,
)
from app.schemas.entry import EntryCreate, EntryUpdate
from app.services.watch_sync_service import (
    DuplicateWatchEntryError,
    record_watch,
    restore_status_after_last_watch,
    sync_watched_films,
)
from app.utils.film_mapper import film_from_schema


class EntryNotFoundError(Exception):
    pass


class DuplicateEntryError(Exception):
    pass


class CsvImportError(Exception):
    pass


class CsvImportConflictError(Exception):
    pass


MAX_IMPORT_ROWS = 5_000
IMPORT_HEADERS = {
    "kinopoisk_id",
    "title",
    "original_title",
    "year",
    "rating",
    "review",
    "watched_at",
    "is_rewatch",
    "genres",
}


@dataclass(frozen=True)
class ImportedEntry:
    row_number: int
    kinopoisk_id: int
    title: str
    original_title: str | None
    year: int | None
    rating: int | None
    review: str | None
    watched_at: date
    is_rewatch: bool
    genres: list[str]


def _restore_spreadsheet_safe(value: str) -> str:
    if len(value) > 1 and value.startswith("'"):
        remainder = value[1:].lstrip()
        if remainder.startswith(("=", "+", "-", "@")):
            return value[1:]
    return value


def _parse_optional_int(value: str, field: str, row_number: int) -> int | None:
    value = value.strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise CsvImportError(f"Row {row_number}: {field} must be an integer") from exc


def _parse_csv_rows(content: bytes) -> list[ImportedEntry]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CsvImportError("CSV must use UTF-8 encoding") from exc

    try:
        reader = csv.DictReader(io.StringIO(text, newline=""))
        if reader.fieldnames is None or set(reader.fieldnames) != IMPORT_HEADERS:
            raise CsvImportError("CSV headers do not match the diary export format")

        rows = []
        for row_number, raw in enumerate(reader, start=2):
            if row_number - 1 > MAX_IMPORT_ROWS:
                raise CsvImportError(f"CSV cannot contain more than {MAX_IMPORT_ROWS} rows")
            if None in raw:
                raise CsvImportError(f"Row {row_number}: too many columns")
            if all(not (value or "").strip() for value in raw.values()):
                continue

            values = {
                key: _restore_spreadsheet_safe(value or "").strip()
                for key, value in raw.items()
            }
            kinopoisk_id = _parse_optional_int(
                values["kinopoisk_id"], "kinopoisk_id", row_number
            )
            if kinopoisk_id is None or kinopoisk_id <= 0:
                raise CsvImportError(f"Row {row_number}: kinopoisk_id must be positive")

            title = values["title"]
            if not title or len(title) > 500:
                raise CsvImportError(f"Row {row_number}: title is required and limited to 500 characters")

            year = _parse_optional_int(values["year"], "year", row_number)
            if year is not None and not 1800 <= year <= 9999:
                raise CsvImportError(f"Row {row_number}: year is outside the supported range")

            rating = _parse_optional_int(values["rating"], "rating", row_number)
            if rating is not None and not 1 <= rating <= 10:
                raise CsvImportError(f"Row {row_number}: rating must be between 1 and 10")

            try:
                watched_at = date.fromisoformat(values["watched_at"])
            except ValueError as exc:
                raise CsvImportError(f"Row {row_number}: watched_at must be YYYY-MM-DD") from exc

            rewatch_value = values["is_rewatch"].casefold()
            if rewatch_value not in {"true", "false", "1", "0", "yes", "no"}:
                raise CsvImportError(f"Row {row_number}: is_rewatch must be a boolean")

            review = values["review"] or None
            if review is not None and len(review) > 10_000:
                raise CsvImportError(f"Row {row_number}: review exceeds 10000 characters")
            genres = [genre.strip() for genre in values["genres"].split(",") if genre.strip()]
            rows.append(
                ImportedEntry(
                    row_number=row_number,
                    kinopoisk_id=kinopoisk_id,
                    title=title,
                    original_title=values["original_title"] or None,
                    year=year,
                    rating=rating,
                    review=review,
                    watched_at=watched_at,
                    is_rewatch=rewatch_value in {"true", "1", "yes"},
                    genres=genres,
                )
            )
        return rows
    except csv.Error as exc:
        raise CsvImportError("CSV content is malformed") from exc


async def import_entries_csv(
    db: AsyncSession, user_id: str, content: bytes
) -> tuple[int, int, int]:
    rows = _parse_csv_rows(content)
    if not rows:
        return 0, 0, 0

    films_by_id: dict[int, Film] = {}
    for row in rows:
        if row.kinopoisk_id in films_by_id:
            continue
        film = await get_film_by_kinopoisk_id(db, row.kinopoisk_id)
        if film is None:
            film = Film(
                kinopoisk_id=row.kinopoisk_id,
                title=row.title,
                original_title=row.original_title,
                year=row.year,
                genres=row.genres,
            )
            db.add(film)
            await db.flush()
        films_by_id[row.kinopoisk_id] = film

    first_date = min(row.watched_at for row in rows)
    last_date = max(row.watched_at for row in rows)
    existing_keys = await list_existing_entry_keys(
        db,
        user_id,
        {film.id for film in films_by_id.values()},
        first_date,
        last_date,
    )

    imported = 0
    skipped = 0
    imported_film_ids: set[str] = set()
    for row in rows:
        film = films_by_id[row.kinopoisk_id]
        entry_key = (film.id, row.watched_at)
        if entry_key in existing_keys:
            skipped += 1
            continue
        db.add(
            Entry(
                user_id=user_id,
                film_id=film.id,
                rating=row.rating,
                review=row.review,
                watched_at=row.watched_at,
                is_rewatch=row.is_rewatch,
            )
        )
        existing_keys.add(entry_key)
        imported += 1
        imported_film_ids.add(film.id)

    try:
        await sync_watched_films(db, user_id, imported_film_ids)
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise CsvImportConflictError from exc
    return imported, skipped, len(rows)


async def create_entry(db: AsyncSession, user_id: str, data: EntryCreate) -> Entry:
    film_data = data.film
    film = await get_film_by_kinopoisk_id(db, film_data.kinopoisk_id)
    if film is None:
        film = film_from_schema(film_data)
        db.add(film)
        await db.flush()

    try:
        entry = await record_watch(
            db,
            user_id,
            film.id,
            data.watched_at,
            rating=data.rating,
            review=data.review,
            is_rewatch=data.is_rewatch,
        )
        await db.commit()
    except DuplicateWatchEntryError as exc:
        await db.rollback()
        raise DuplicateEntryError from exc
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
    await restore_status_after_last_watch(
        db, user_id, entry.film_id, entry.id
    )
    await db.delete(entry)
    await db.commit()