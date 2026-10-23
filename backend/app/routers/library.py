from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import CurrentUser
from app.db.models.film import Film
from app.db.models.user_film import FilmStatus, UserFilm
from app.db.session import get_db
from app.schemas.film import FilmSearchItem
from app.schemas.user_film import (
    UserFilmCreate,
    UserFilmListResponse,
    UserFilmRead,
    UserFilmUpdate,
    WatchlistCreate,
)
from app.services.user_film_service import (
    DuplicateUserFilmError,
    UserFilmNotFoundError,
    create_user_film,
    delete_user_film,
    get_user_library,
    update_user_film,
)

router = APIRouter(tags=["library"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


def _to_user_film_read(user_film: UserFilm) -> UserFilmRead:
    film: Film = user_film.film
    return UserFilmRead(
        id=user_film.id,
        film=FilmSearchItem(
            kinopoisk_id=film.kinopoisk_id,
            title=film.title,
            original_title=film.original_title,
            year=film.year,
            poster_url=film.poster_path,
            genres=film.genres or [],
            runtime=film.runtime,
            description=film.description,
            rating_kp=float(film.rating_kp) if film.rating_kp is not None else None,
            rating_imdb=float(film.rating_imdb) if film.rating_imdb is not None else None,
        ),
        status=FilmStatus(user_film.status),
        is_favorite=user_film.is_favorite,
        created_at=user_film.created_at,
        updated_at=user_film.updated_at,
    )


def _raise_library_error(exc: Exception) -> None:
    if isinstance(exc, UserFilmNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Library item not found",
        ) from exc
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="This film is already in your library",
    ) from exc


async def _list_library(
    current_user: CurrentUser,
    db: DbSession,
    status_filter: FilmStatus | None,
    is_favorite: bool | None,
    limit: int,
    offset: int,
) -> UserFilmListResponse:
    user_films, total = await get_user_library(
        db,
        str(current_user.id),
        status_filter,
        is_favorite,
        limit,
        offset,
    )
    return UserFilmListResponse(
        results=[_to_user_film_read(item) for item in user_films],
        total=total,
        limit=limit,
        offset=offset,
    )


async def _create_library_item(
    data: UserFilmCreate,
    current_user: CurrentUser,
    db: DbSession,
    *,
    force_planned: bool = False,
) -> UserFilmRead:
    try:
        user_film = await create_user_film(
            db,
            str(current_user.id),
            data,
            force_planned=force_planned,
        )
    except DuplicateUserFilmError as exc:
        _raise_library_error(exc)
    return _to_user_film_read(user_film)


@router.get("/library", response_model=UserFilmListResponse)
async def read_library(
    current_user: CurrentUser,
    db: DbSession,
    status_filter: Annotated[FilmStatus | None, Query(alias="status")] = None,
    is_favorite: bool | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> UserFilmListResponse:
    return await _list_library(
        current_user, db, status_filter, is_favorite, limit, offset
    )


@router.post(
    "/library", response_model=UserFilmRead, status_code=status.HTTP_201_CREATED
)
async def add_to_library(
    data: UserFilmCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> UserFilmRead:
    return await _create_library_item(data, current_user, db)


@router.patch("/library/{user_film_id}", response_model=UserFilmRead)
async def patch_library_item(
    user_film_id: str,
    data: UserFilmUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> UserFilmRead:
    try:
        user_film = await update_user_film(
            db, str(current_user.id), user_film_id, data
        )
    except UserFilmNotFoundError as exc:
        _raise_library_error(exc)
    return _to_user_film_read(user_film)


@router.delete("/library/{user_film_id}", status_code=status.HTTP_204_NO_CONTENT)
@router.delete("/watchlist/{user_film_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_from_library(
    user_film_id: str,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    try:
        await delete_user_film(db, str(current_user.id), user_film_id)
    except UserFilmNotFoundError as exc:
        _raise_library_error(exc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/watchlist", response_model=UserFilmListResponse)
async def read_watchlist(
    current_user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> UserFilmListResponse:
    return await _list_library(
        current_user,
        db,
        FilmStatus.PLANNED,
        None,
        limit,
        offset,
    )


@router.post(
    "/watchlist", response_model=UserFilmRead, status_code=status.HTTP_201_CREATED
)
async def add_to_watchlist(
    data: WatchlistCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> UserFilmRead:
    return await _create_library_item(
        UserFilmCreate(film=data.film),
        current_user,
        db,
        force_planned=True,
    )