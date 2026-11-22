import asyncio
import hashlib
import json
import logging
import time
from typing import Any

import httpx
from pydantic import ValidationError
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings
from app.schemas.film import FilmSearchItem

logger = logging.getLogger(__name__)
SEARCH_CACHE_TTL_SECONDS = 24 * 60 * 60
SEARCH_PAGE_SIZE = 10
CATALOG_PAGE_SIZE = 8
REQUEST_TIMEOUT = httpx.Timeout(20.0, connect=6.0)
MAX_ATTEMPTS = 3
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
DEFAULT_TITLE = "Без названия"


class PoiskKinoError(Exception):
    """Provider failure. The API maps it to HTTP 502."""


class PoiskKinoPageLimitError(PoiskKinoError):
    """Requested page is outside the range available on the current plan."""


# Small in-process cache so the catalog and search stay fast (and survive a
# Redis outage) without extra provider requests.
_memory_cache: dict[str, tuple[float, str]] = {}
_MEMORY_CACHE_MAX_ENTRIES = 128
_client: httpx.AsyncClient | None = None


def clear_memory_cache() -> None:
    _memory_cache.clear()


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
            follow_redirects=True,
        )
    return _client


async def close_client() -> None:
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
    _client = None


def _cache_key(query: str, page: int) -> str:
    normalized_query = " ".join(query.casefold().split())
    query_hash = hashlib.sha256(normalized_query.encode("utf-8")).hexdigest()
    return f"poiskkino:search:{query_hash}:{page}"


def _catalog_cache_key(page: int) -> str:
    return f"poiskkino:catalog:{page}"


def _memory_get(key: str) -> str | None:
    entry = _memory_cache.get(key)
    if entry is None:
        return None
    expires_at, value = entry
    if expires_at < time.monotonic():
        _memory_cache.pop(key, None)
        return None
    return value


def _memory_set(key: str, value: str) -> None:
    if len(_memory_cache) >= _MEMORY_CACHE_MAX_ENTRIES:
        oldest = min(_memory_cache, key=lambda item: _memory_cache[item][0])
        _memory_cache.pop(oldest, None)
    _memory_cache[key] = (time.monotonic() + SEARCH_CACHE_TTL_SECONDS, value)


async def _cache_read(redis: Redis, key: str) -> str | None:
    cached = _memory_get(key)
    if cached is not None:
        return cached
    try:
        cached = await redis.get(key)
    except RedisError as exc:
        logger.warning("Redis cache read failed: %s", type(exc).__name__)
        return None
    if cached:
        _memory_set(key, cached)
    return cached


async def _cache_write(redis: Redis, key: str, value: str) -> None:
    _memory_set(key, value)
    try:
        await redis.set(key, value, ex=SEARCH_CACHE_TTL_SECONDS)
    except RedisError as exc:
        logger.warning("Redis cache write failed: %s", type(exc).__name__)


def _nested_value(value: Any, key: str) -> Any:
    return value.get(key) if isinstance(value, dict) else None


def _clean_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None


def _first_name(movie: dict[str, Any]) -> str | None:
    names = movie.get("names")
    if not isinstance(names, list):
        return None
    for name in names:
        candidate = _clean_text(_nested_value(name, "name"))
        if candidate:
            return candidate
    return None


def _map_movie(movie: dict[str, Any]) -> FilmSearchItem:
    try:
        movie_id = int(movie.get("id", movie.get("kinopoiskId")))
    except (TypeError, ValueError) as exc:
        raise PoiskKinoError("PoiskKino returned a movie without a valid id") from exc
    if movie_id <= 0:
        raise PoiskKinoError("PoiskKino returned a movie with a non-positive id")

    poster = movie.get("poster")
    poster_url = poster if isinstance(poster, str) else _nested_value(poster, "url")
    genres = movie.get("genres") or []
    genre_names = [
        genre if isinstance(genre, str) else _nested_value(genre, "name")
        for genre in genres
        if isinstance(genre, (str, dict))
    ]
    rating = movie.get("rating") or {}

    title = (
        _clean_text(movie.get("name"))
        or _clean_text(movie.get("alternativeName"))
        or _first_name(movie)
        or DEFAULT_TITLE
    )
    original_title = _clean_text(movie.get("alternativeName")) or _clean_text(
        movie.get("enName")
    )
    if original_title == title:
        original_title = None

    runtime = movie.get("movieLength") or None
    if not runtime and (movie.get("isSeries") or movie.get("type") == "tv-series"):
        runtime = movie.get("seriesLength") or None

    return FilmSearchItem(
        kinopoisk_id=movie_id,
        title=title,
        original_title=original_title,
        year=movie.get("year"),
        poster_url=poster_url,
        genres=[name for name in genre_names if isinstance(name, str) and name],
        runtime=runtime,
        description=_clean_text(movie.get("description"))
        or _clean_text(movie.get("shortDescription")),
        rating_kp=_nested_value(rating, "kp") or movie.get("rating_kp"),
        rating_imdb=_nested_value(rating, "imdb") or movie.get("rating_imdb"),
    )


def _map_movies(docs: Any) -> list[FilmSearchItem]:
    if not isinstance(docs, list):
        raise PoiskKinoError("PoiskKino returned an unexpected response")

    movies: list[FilmSearchItem] = []
    skipped = 0
    for movie in docs:
        if not isinstance(movie, dict):
            skipped += 1
            continue
        try:
            movies.append(_map_movie(movie))
        except (PoiskKinoError, ValidationError) as exc:
            skipped += 1
            logger.warning("Skipping malformed PoiskKino movie: %s", exc)

    if skipped:
        logger.warning("Skipped %s malformed PoiskKino movie(s)", skipped)
    if not movies and docs:
        raise PoiskKinoError("PoiskKino returned only malformed movies")
    return movies


def _normalize_total_pages(payload: dict[str, Any]) -> int:
    raw_pages = payload.get("pages", 1)
    if isinstance(raw_pages, bool) or not isinstance(raw_pages, int):
        try:
            raw_pages = int(raw_pages)
        except (TypeError, ValueError):
            raw_pages = 1
    if raw_pages < 1:
        raw_pages = 1
    # The demo plan only serves pages 1..POISKKINO_MAX_PAGE, so never advertise
    # pages the frontend cannot open.
    return min(raw_pages, max(1, settings.POISKKINO_MAX_PAGE))


def _provider_message(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return response.text[:300]
    if isinstance(payload, dict):
        for key in ("message", "detail", "error"):
            value = payload.get(key)
            if isinstance(value, str):
                return value
    return response.text[:300]


def _retry_after_seconds(response: httpx.Response) -> float | None:
    raw = response.headers.get("retry-after")
    if not raw:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        return None


def _raise_for_status(response: httpx.Response) -> None:
    status_code = response.status_code
    if status_code < 400:
        return

    message = _provider_message(response)
    lowered = message.lower()
    logger.warning(
        "PoiskKino HTTP %s: %s", status_code, message[:200].replace("\n", " ")
    )

    if status_code == 401:
        raise PoiskKinoPageLimitError(
            "Ключ PoiskKino отклонён. Проверьте POISKKINO_API_KEY."
        )
    if status_code == 403:
        if "тариф" in lowered or "страниц" in lowered:
            raise PoiskKinoPageLimitError(
                "На текущем тарифе PoiskKino доступны только первые "
                f"{settings.POISKKINO_MAX_PAGE} страниц каталога."
            )
        raise PoiskKinoError("Квота запросов PoiskKino исчерпана на сегодня")
    if status_code == 429:
        raise PoiskKinoError("PoiskKino ограничил частоту запросов, повторите позже")
    raise PoiskKinoError("Сервис фильмов временно недоступен")


async def _provider_get_json(path: str, params: dict[str, Any]) -> dict[str, Any]:
    url = f"{settings.POISKKINO_BASE_URL.rstrip('/')}{path}"
    headers = {"X-API-KEY": settings.POISKKINO_API_KEY}
    client = _get_client()
    last_error: Exception | None = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = await client.get(url, params=params, headers=headers)
        except (
            httpx.ConnectError,
            httpx.ConnectTimeout,
            httpx.ReadTimeout,
            httpx.WriteError,
            httpx.RemoteProtocolError,
        ) as exc:
            last_error = exc
            logger.warning(
                "PoiskKino request failed (attempt %s/%s): %s",
                attempt,
                MAX_ATTEMPTS,
                type(exc).__name__,
            )
            if attempt < MAX_ATTEMPTS:
                await asyncio.sleep(0.3 * attempt)
                continue
            raise PoiskKinoError(
                "Сервис фильмов временно недоступен, попробуйте ещё раз"
            ) from exc

        if response.status_code in RETRYABLE_STATUS and attempt < MAX_ATTEMPTS:
            delay = _retry_after_seconds(response) or 0.4 * attempt
            logger.warning(
                "PoiskKino returned %s, retrying in %.1fs", response.status_code, delay
            )
            await asyncio.sleep(min(delay, 3.0))
            continue

        _raise_for_status(response)

        try:
            payload = response.json()
        except ValueError as exc:
            raise PoiskKinoError(
                "Сервис фильмов вернул неожиданный ответ"
            ) from exc
        if not isinstance(payload, dict):
            raise PoiskKinoError("Сервис фильмов вернул неожиданный ответ")
        return payload

    raise PoiskKinoError("Сервис фильмов временно недоступен") from last_error


async def _fetch_provider_search(query: str, page: int) -> dict[str, Any]:
    payload = await _provider_get_json(
        "/movie/search",
        {"query": query, "page": page, "limit": SEARCH_PAGE_SIZE},
    )
    if not isinstance(payload.get("docs"), list):
        raise PoiskKinoError("PoiskKino returned an unexpected response")
    return payload


async def _fetch_provider_catalog(page: int) -> dict[str, Any]:
    payload = await _provider_get_json(
        "/movie",
        {
            "page": page,
            "limit": CATALOG_PAGE_SIZE,
            "sortField": "rating.kp",
            "sortType": -1,
            "rating.kp": "7-10",
            "votes.kp": "100000-9999999",
            "type": "movie",
        },
    )
    if not isinstance(payload.get("docs"), list):
        raise PoiskKinoError("PoiskKino returned an unexpected catalog response")
    return payload


async def _read_cache(
    redis: Redis, key: str
) -> tuple[list[FilmSearchItem], int] | None:
    cached = await _cache_read(redis, key)
    if not cached:
        return None
    try:
        payload = json.loads(cached)
        results = [
            FilmSearchItem.model_validate(item) for item in payload["results"]
        ]
        total_pages = int(payload["total_pages"])
        if total_pages < 1:
            raise ValueError("invalid total_pages")
        return results, total_pages
    except (KeyError, TypeError, ValueError):
        logger.warning("Ignoring malformed PoiskKino cache entry")
        return None


async def _store_cache(
    redis: Redis, key: str, results: list[FilmSearchItem], total_pages: int
) -> None:
    await _cache_write(
        redis,
        key,
        json.dumps(
            {
                "results": [item.model_dump() for item in results],
                "total_pages": total_pages,
            }
        ),
    )


async def search_films(
    redis: Redis, query: str, page: int
) -> tuple[list[FilmSearchItem], int, str]:
    normalized_query = " ".join(query.split())
    key = _cache_key(normalized_query, page)

    cached = await _read_cache(redis, key)
    if cached is not None:
        results, total_pages = cached
        return results, total_pages, "cache"

    payload = await _fetch_provider_search(normalized_query, page)
    results = _map_movies(payload.get("docs"))
    total_pages = _normalize_total_pages(payload)
    await _store_cache(redis, key, results, total_pages)
    return results, total_pages, "poiskkino"


async def browse_films(
    redis: Redis, page: int
) -> tuple[list[FilmSearchItem], int, str]:
    key = _catalog_cache_key(page)

    cached = await _read_cache(redis, key)
    if cached is not None:
        results, total_pages = cached
        return results, total_pages, "cache"

    payload = await _fetch_provider_catalog(page)
    results = _map_movies(payload.get("docs"))
    total_pages = _normalize_total_pages(payload)
    await _store_cache(redis, key, results, total_pages)
    return results, total_pages, "poiskkino"
