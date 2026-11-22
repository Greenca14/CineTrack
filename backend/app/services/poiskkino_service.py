import hashlib
import json
import logging
from typing import Any

import httpx
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings
from app.schemas.film import FilmSearchItem

logger = logging.getLogger(__name__)
SEARCH_CACHE_TTL_SECONDS = 24 * 60 * 60
SEARCH_PAGE_SIZE = 10
CATALOG_PAGE_SIZE = 8


class PoiskKinoError(Exception):
    pass


def _cache_key(query: str, page: int) -> str:
    normalized_query = " ".join(query.casefold().split())
    query_hash = hashlib.sha256(normalized_query.encode("utf-8")).hexdigest()
    return f"poiskkino:search:{query_hash}:{page}"


def _nested_value(value: Any, key: str) -> Any:
    return value.get(key) if isinstance(value, dict) else None


def _map_movie(movie: dict[str, Any]) -> FilmSearchItem:
    try:
        movie_id = int(movie.get("id", movie.get("kinopoiskId")))
    except (TypeError, ValueError) as exc:
        raise PoiskKinoError("PoiskKino returned a movie without a valid id") from exc

    poster = movie.get("poster")
    poster_url = poster if isinstance(poster, str) else _nested_value(poster, "url")
    genres = movie.get("genres") or []
    genre_names = [
        genre if isinstance(genre, str) else genre.get("name")
        for genre in genres
        if isinstance(genre, (str, dict))
    ]
    rating = movie.get("rating") or {}

    return FilmSearchItem(
        kinopoisk_id=movie_id,
        title=movie.get("name") or movie.get("title") or "Untitled",
        original_title=movie.get("alternativeName") or movie.get("originalName"),
        year=movie.get("year"),
        poster_url=poster_url,
        genres=[name for name in genre_names if name],
        runtime=movie.get("movieLength") or movie.get("runtime"),
        description=movie.get("description"),
        rating_kp=_nested_value(rating, "kp") or movie.get("rating_kp"),
        rating_imdb=_nested_value(rating, "imdb") or movie.get("rating_imdb"),
    )


async def _fetch_provider_search(query: str, page: int) -> dict[str, Any]:
    url = f"{settings.POISKKINO_BASE_URL.rstrip('/')}/movie/search"
    headers = {"X-API-KEY": settings.POISKKINO_API_KEY}
    params = {"query": query, "page": page, "limit": SEARCH_PAGE_SIZE}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params, headers=headers)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("PoiskKino search request failed: %s", type(exc).__name__)
        raise PoiskKinoError("Movie provider is temporarily unavailable") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("docs"), list):
        raise PoiskKinoError("PoiskKino returned an unexpected response")
    return payload


async def _fetch_provider_catalog(page: int) -> dict[str, Any]:
    url = f"{settings.POISKKINO_BASE_URL.rstrip('/')}/movie"
    headers = {"X-API-KEY": settings.POISKKINO_API_KEY}
    params = {
        "page": page,
        "limit": CATALOG_PAGE_SIZE,
        "sortField": "rating.kp",
        "sortType": -1,
        "notNullFields": "rating.kp",
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params, headers=headers)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("PoiskKino catalog request failed: %s", type(exc).__name__)
        raise PoiskKinoError("Movie catalog is temporarily unavailable") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("docs"), list):
        raise PoiskKinoError("PoiskKino returned an unexpected catalog response")
    return payload


async def search_films(
    redis: Redis, query: str, page: int
) -> tuple[list[FilmSearchItem], int, str]:
    normalized_query = " ".join(query.split())
    key = _cache_key(normalized_query, page)

    try:
        cached = await redis.get(key)
    except RedisError as exc:
        logger.warning("Redis search cache read failed: %s", type(exc).__name__)
        cached = None

    if cached:
        try:
            cache_payload = json.loads(cached)
            results = [FilmSearchItem.model_validate(item) for item in cache_payload["results"]]
            return results, cache_payload["total_pages"], "cache"
        except (KeyError, TypeError, ValueError):
            logger.warning("Ignoring malformed PoiskKino cache entry")

    payload = await _fetch_provider_search(normalized_query, page)
    results = [_map_movie(movie) for movie in payload["docs"] if isinstance(movie, dict)]
    total_pages = payload.get("pages", 1)
    if not isinstance(total_pages, int) or total_pages < 1:
        total_pages = 1

    try:
        await redis.set(
            key,
            json.dumps(
                {
                    "results": [item.model_dump() for item in results],
                    "total_pages": total_pages,
                }
            ),
            ex=SEARCH_CACHE_TTL_SECONDS,
        )
    except RedisError as exc:
        logger.warning("Redis search cache write failed: %s", type(exc).__name__)

    return results, total_pages, "poiskkino"


async def browse_films(
    redis: Redis, page: int
) -> tuple[list[FilmSearchItem], int, str]:
    key = f"poiskkino:catalog:{page}"

    try:
        cached = await redis.get(key)
    except RedisError as exc:
        logger.warning("Redis catalog cache read failed: %s", type(exc).__name__)
        cached = None

    if cached:
        try:
            cache_payload = json.loads(cached)
            results = [
                FilmSearchItem.model_validate(item)
                for item in cache_payload["results"]
            ]
            return results, cache_payload["total_pages"], "cache"
        except (KeyError, TypeError, ValueError):
            logger.warning("Ignoring malformed PoiskKino catalog cache entry")

    payload = await _fetch_provider_catalog(page)
    results = [
        _map_movie(movie) for movie in payload["docs"] if isinstance(movie, dict)
    ]
    total_pages = payload.get("pages", 1)
    if not isinstance(total_pages, int) or total_pages < 1:
        total_pages = 1

    try:
        await redis.set(
            key,
            json.dumps(
                {
                    "results": [item.model_dump() for item in results],
                    "total_pages": total_pages,
                }
            ),
            ex=SEARCH_CACHE_TTL_SECONDS,
        )
    except RedisError as exc:
        logger.warning("Redis catalog cache write failed: %s", type(exc).__name__)

    return results, total_pages, "poiskkino"