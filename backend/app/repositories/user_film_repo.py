from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.film import Film
from app.db.models.user_film import FilmStatus, LibrarySort, UserFilm


async def get_film_by_kinopoisk_id(
    db: AsyncSession, kinopoisk_id: int
) -> Film | None:
    return await db.scalar(
        select(Film).where(Film.kinopoisk_id == kinopoisk_id)
    )


async def get_user_film(
    db: AsyncSession, user_id: str, user_film_id: str
) -> UserFilm | None:
    return await db.scalar(
        select(UserFilm).where(
            UserFilm.id == user_film_id,
            UserFilm.user_id == user_id,
        )
    )


async def get_user_film_by_film_id(
    db: AsyncSession, user_id: str, film_id: str
) -> UserFilm | None:
    return await db.scalar(
        select(UserFilm).where(
            UserFilm.user_id == user_id,
            UserFilm.film_id == film_id,
        )
    )


async def list_user_films(
    db: AsyncSession,
    user_id: str,
    status: FilmStatus | None,
    is_favorite: bool | None,
    limit: int,
    offset: int,
    sort_by: LibrarySort = LibrarySort.RECENT,
) -> tuple[list[UserFilm], int]:
    filters = [UserFilm.user_id == user_id]
    if status is not None:
        filters.append(UserFilm.status == status.value)
    if is_favorite is not None:
        filters.append(UserFilm.is_favorite.is_(is_favorite))

    total = await db.scalar(
        select(func.count()).select_from(UserFilm).where(*filters)
    )
    query = select(UserFilm).where(*filters)
    if sort_by == LibrarySort.TITLE:
        query = query.join(Film, Film.id == UserFilm.film_id).order_by(
            func.lower(Film.title).asc(),
            UserFilm.updated_at.desc(),
            UserFilm.id.asc(),
        )
    elif sort_by == LibrarySort.STATUS:
        status_order = case(
            *(
                (UserFilm.status == film_status.value, index)
                for index, film_status in enumerate(FilmStatus)
            ),
            else_=len(FilmStatus),
        )
        query = query.join(Film, Film.id == UserFilm.film_id).order_by(
            status_order,
            UserFilm.is_favorite.desc(),
            func.lower(Film.title).asc(),
            UserFilm.id.asc(),
        )
    else:
        query = query.order_by(
            UserFilm.is_favorite.desc(),
            UserFilm.updated_at.desc(),
            UserFilm.id.asc(),
        )

    user_films = (
        await db.scalars(query.limit(limit).offset(offset))
    ).all()
    return list(user_films), total or 0