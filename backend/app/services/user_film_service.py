from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user_film import FilmStatus, LibrarySort, UserFilm
from app.repositories.user_film_repo import (
    get_film_by_kinopoisk_id,
    get_user_film,
    list_user_films,
)
from app.schemas.user_film import UserFilmCreate, UserFilmUpdate
from app.services.watch_sync_service import (
    DuplicateWatchEntryError,
    record_watch,
)
from app.utils.film_mapper import film_from_schema


class UserFilmNotFoundError(Exception):
    pass


class DuplicateUserFilmError(Exception):
    pass


async def create_user_film(
    db: AsyncSession,
    user_id: str,
    data: UserFilmCreate,
    *,
    force_planned: bool = False,
) -> UserFilm:
    film_data = data.film
    film = await get_film_by_kinopoisk_id(db, film_data.kinopoisk_id)
    if film is None:
        film = film_from_schema(film_data)
        db.add(film)
        await db.flush()

    user_film = UserFilm(
        user_id=user_id,
        film_id=film.id,
        status=(FilmStatus.PLANNED if force_planned else data.status).value,
        status_before_watched=(
            FilmStatus.NOT_WATCHED.value
            if not force_planned and data.status == FilmStatus.WATCHED
            else None
        ),
        is_favorite=False if force_planned else data.is_favorite,
    )
    db.add(user_film)
    try:
        if not force_planned and data.status == FilmStatus.WATCHED:
            if data.watched_at is None:
                raise ValueError("watched_at is required when status is watched")
            await db.flush()
            await record_watch(
                db,
                user_id,
                film.id,
                data.watched_at,
                rating=data.rating,
                review=data.review,
                is_rewatch=data.is_rewatch,
                allow_existing=True,
            )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise DuplicateUserFilmError from exc
    await db.refresh(user_film)
    return user_film


async def get_user_library(
    db: AsyncSession,
    user_id: str,
    status: FilmStatus | None,
    is_favorite: bool | None,
    limit: int,
    offset: int,
    sort_by: LibrarySort = LibrarySort.RECENT,
) -> tuple[list[UserFilm], int]:
    return await list_user_films(
        db, user_id, status, is_favorite, limit, offset, sort_by
    )


async def update_user_film(
    db: AsyncSession,
    user_id: str,
    user_film_id: str,
    data: UserFilmUpdate,
) -> UserFilm:
    user_film = await get_user_film(db, user_id, user_film_id)
    if user_film is None:
        raise UserFilmNotFoundError

    updates = data.model_dump(exclude_unset=True)
    if updates.get("status") == FilmStatus.WATCHED:
        watched_at = updates.get("watched_at")
        if watched_at is None:
            raise ValueError("watched_at is required when status is watched")
        try:
            await record_watch(
                db,
                user_id,
                user_film.film_id,
                watched_at,
                rating=updates.get("rating"),
                review=updates.get("review"),
                is_rewatch=updates.get("is_rewatch"),
                allow_existing=True,
            )
        except IntegrityError as exc:
            await db.rollback()
            raise DuplicateWatchEntryError from exc
    elif "status" in updates:
        user_film.status = updates["status"].value
        user_film.status_before_watched = None

    if "is_favorite" in updates:
        user_film.is_favorite = updates["is_favorite"]

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        if updates.get("status") == FilmStatus.WATCHED:
            raise DuplicateWatchEntryError from exc
        raise DuplicateUserFilmError from exc
    await db.refresh(user_film)
    return user_film


async def delete_user_film(
    db: AsyncSession, user_id: str, user_film_id: str
) -> None:
    user_film = await get_user_film(db, user_id, user_film_id)
    if user_film is None:
        raise UserFilmNotFoundError
    await db.delete(user_film)
    await db.commit()