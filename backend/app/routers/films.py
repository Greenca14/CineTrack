import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_redis
from app.db.models.film import Film
from app.db.session import get_db
from app.repositories.entry_repo import get_film_by_kinopoisk_id
from app.schemas.film import FilmDetails, FilmSearchResponse
from app.services.poiskkino_service import (
    PoiskKinoError,
    PoiskKinoPageLimitError,
    browse_films,
    fetch_film_details,
    search_films,
)
from app.utils.film_mapper import to_film_search_item

router = APIRouter(prefix="/films", tags=["films"])
logger = logging.getLogger(__name__)
RedisClient = Annotated[Redis, Depends(get_redis)]
DbSession = Annotated[AsyncSession, Depends(get_db)]
MaxPage = Annotated[int, Query(ge=1, le=settings.POISKKINO_MAX_PAGE)]


def _raise_provider_error(exc: PoiskKinoError) -> None:
    if isinstance(exc, PoiskKinoPageLimitError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=str(exc),
    ) from exc


@router.get("/search", response_model=FilmSearchResponse)
async def search_movies(
    redis: RedisClient,
    q: Annotated[str, Query(min_length=1, max_length=200)],
    page: MaxPage = 1,
) -> FilmSearchResponse:
    if not q.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Search query must not be blank",
        )

    try:
        results, total_pages, source = await search_films(redis, q, page)
    except PoiskKinoError as exc:
        _raise_provider_error(exc)

    return FilmSearchResponse(results=results, total_pages=total_pages, source=source)


@router.get("/catalog", response_model=FilmSearchResponse)
async def browse_catalog(
    redis: RedisClient,
    page: MaxPage = 1,
) -> FilmSearchResponse:
    try:
        results, total_pages, source = await browse_films(redis, page)
    except PoiskKinoError as exc:
        _raise_provider_error(exc)

    return FilmSearchResponse(results=results, total_pages=total_pages, source=source)


@router.get("/{kinopoisk_id}", response_model=FilmDetails)
async def read_film_details(
    kinopoisk_id: Annotated[int, Path(ge=1)],
    redis: RedisClient,
    db: DbSession,
) -> FilmDetails:
    """Full film card; falls back to locally stored data if the provider fails."""
    try:
        return await fetch_film_details(redis, kinopoisk_id)
    except PoiskKinoError as exc:
        stored: Film | None = await get_film_by_kinopoisk_id(db, kinopoisk_id)
        if stored is None:
            _raise_provider_error(exc)
        logger.warning(
            "Serving stored film %s because the provider failed: %s",
            kinopoisk_id,
            exc,
        )
        return FilmDetails(**to_film_search_item(stored).model_dump())
