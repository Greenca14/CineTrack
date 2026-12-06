from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entry import Entry
from app.db.models.user_film import FilmStatus, UserFilm
from app.repositories.user_film_repo import get_user_film_by_film_id


class DuplicateWatchEntryError(Exception):
    pass


async def _mark_user_film_watched(
    db: AsyncSession, user_id: str, film_id: str
) -> UserFilm:
    user_film = await get_user_film_by_film_id(db, user_id, film_id)
    if user_film is None:
        user_film = UserFilm(
            user_id=user_id,
            film_id=film_id,
            status=FilmStatus.WATCHED.value,
            status_before_watched=FilmStatus.NOT_WATCHED.value,
        )
        db.add(user_film)
    elif user_film.status != FilmStatus.WATCHED.value:
        user_film.status_before_watched = user_film.status
        user_film.status = FilmStatus.WATCHED.value
    return user_film


async def sync_watched_films(
    db: AsyncSession, user_id: str, film_ids: set[str]
) -> None:
    if not film_ids:
        return

    film_id_list = list(film_ids)
    by_film_id: dict[str, UserFilm] = {}
    for offset in range(0, len(film_id_list), 500):
        batch = film_id_list[offset : offset + 500]
        user_films = (
            await db.scalars(
                select(UserFilm).where(
                    UserFilm.user_id == user_id,
                    UserFilm.film_id.in_(batch),
                )
            )
        ).all()
        by_film_id.update(
            {user_film.film_id: user_film for user_film in user_films}
        )

    for film_id in film_id_list:
        user_film = by_film_id.get(film_id)
        if user_film is None:
            db.add(
                UserFilm(
                    user_id=user_id,
                    film_id=film_id,
                    status=FilmStatus.WATCHED.value,
                    status_before_watched=FilmStatus.NOT_WATCHED.value,
                )
            )
        elif user_film.status != FilmStatus.WATCHED.value:
            user_film.status_before_watched = user_film.status
            user_film.status = FilmStatus.WATCHED.value


async def record_watch(
    db: AsyncSession,
    user_id: str,
    film_id: str,
    watched_at: date,
    *,
    rating: int | None = None,
    review: str | None = None,
    is_rewatch: bool | None = None,
    allow_existing: bool = False,
) -> Entry:
    existing_entry = await db.scalar(
        select(Entry).where(
            Entry.user_id == user_id,
            Entry.film_id == film_id,
            Entry.watched_at == watched_at,
        )
    )
    if existing_entry is not None:
        if not allow_existing:
            raise DuplicateWatchEntryError
        await _mark_user_film_watched(db, user_id, film_id)
        return existing_entry

    if is_rewatch is None:
        previous_entry_id = await db.scalar(
            select(Entry.id)
            .where(
                Entry.user_id == user_id,
                Entry.film_id == film_id,
                Entry.watched_at < watched_at,
            )
            .limit(1)
        )
        is_rewatch = previous_entry_id is not None

    entry = Entry(
        user_id=user_id,
        film_id=film_id,
        rating=rating,
        review=review,
        watched_at=watched_at,
        is_rewatch=is_rewatch,
    )
    db.add(entry)
    await _mark_user_film_watched(db, user_id, film_id)
    return entry


async def restore_status_after_last_watch(
    db: AsyncSession, user_id: str, film_id: str, deleted_entry_id: str
) -> None:
    another_entry_id = await db.scalar(
        select(Entry.id)
        .where(
            Entry.user_id == user_id,
            Entry.film_id == film_id,
            Entry.id != deleted_entry_id,
        )
        .limit(1)
    )
    if another_entry_id is not None:
        return

    user_film = await get_user_film_by_film_id(db, user_id, film_id)
    if (
        user_film is not None
        and user_film.status == FilmStatus.WATCHED.value
        and user_film.status_before_watched is not None
    ):
        user_film.status = user_film.status_before_watched
        user_film.status_before_watched = None
