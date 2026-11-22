from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from redis.asyncio import Redis

from app.core.dependencies import get_redis
from app.schemas.film import FilmSearchResponse
from app.services.poiskkino_service import PoiskKinoError, browse_films, search_films

router = APIRouter(prefix="/films", tags=["films"])
RedisClient = Annotated[Redis, Depends(get_redis)]


@router.get("/search", response_model=FilmSearchResponse)
async def search_movies(
    redis: RedisClient,
    q: Annotated[str, Query(min_length=1, max_length=200)],
    page: Annotated[int, Query(ge=1, le=500)] = 1,
) -> FilmSearchResponse:
    if not q.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Search query must not be blank",
        )

    try:
        results, total_pages, source = await search_films(redis, q, page)
    except PoiskKinoError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return FilmSearchResponse(results=results, total_pages=total_pages, source=source)


@router.get("/catalog", response_model=FilmSearchResponse)
async def browse_catalog(
    redis: RedisClient,
    page: Annotated[int, Query(ge=1, le=500)] = 1,
) -> FilmSearchResponse:
    try:
        results, total_pages, source = await browse_films(redis, page)
    except PoiskKinoError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return FilmSearchResponse(results=results, total_pages=total_pages, source=source)