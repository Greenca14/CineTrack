from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entry import Entry
from app.db.models.film import Film
from app.repositories.feed_repo import list_followed_entries
from app.schemas.entry import EntryRead
from app.schemas.film import FilmSearchItem
from app.schemas.social import FeedItem, FeedResponse


def _entry_read(entry: Entry) -> EntryRead:
    film: Film = entry.film
    return EntryRead(
        id=entry.id,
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
        rating=entry.rating,
        review=entry.review,
        watched_at=entry.watched_at,
        is_rewatch=entry.is_rewatch,
    )


async def get_feed(
    db: AsyncSession, user_id: str, limit: int, offset: int
) -> FeedResponse:
    rows = await list_followed_entries(db, user_id, limit, offset)
    return FeedResponse(
        results=[
            FeedItem(username=username, entry=_entry_read(entry))
            for entry, username in rows
        ],
        limit=limit,
        offset=offset,
    )