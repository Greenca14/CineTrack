from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.film import Film
from app.db.models.user_film import FilmStatus, UserFilm
from app.repositories.user_film_repo import (
    get_film_by_kinopoisk_id,
    get_user_film,
    list_user_films,
)
from app.schemas.user_film import UserFilmCreate, UserFilmUpdate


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

    user_film = UserFilm(
        user_id=user_id,
        film_id=film.id,
        status=(FilmStatus.PLANNED if force_planned else data.status).value,
        is_favorite=False if force_planned else data.is_favorite,
    )
    db.add(user_film)
    try:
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
) -> tuple[list[UserFilm], int]:
    return await list_user_films(
        db, user_id, status, is_favorite, limit, offset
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
    if "status" in updates:
        updates["status"] = updates["status"].value
    for field, value in updates.items():
        setattr(user_film, field, value)

    await db.commit()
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