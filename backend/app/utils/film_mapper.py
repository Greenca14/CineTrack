"""Map Film ORM rows to API schemas and back."""

from app.db.models.film import Film
from app.schemas.film import FilmSearchItem


def to_film_search_item(film: Film) -> FilmSearchItem:
    return FilmSearchItem(
        kinopoisk_id=film.kinopoisk_id,
        title=film.title,
        original_title=film.original_title,
        year=film.year,
        year_end=film.year_end,
        poster_url=film.poster_path,
        genres=film.genres or [],
        runtime=film.runtime,
        description=film.description,
        rating_kp=float(film.rating_kp) if film.rating_kp is not None else None,
        rating_imdb=(
            float(film.rating_imdb) if film.rating_imdb is not None else None
        ),
        is_series=bool(film.is_series),
        episodes=film.episodes,
        episode_runtime=film.episode_runtime,
        countries=film.countries or [],
        age_rating=film.age_rating,
        votes_kp=film.votes_kp,
        imdb_id=film.imdb_id,
    )


def film_from_schema(data: FilmSearchItem) -> Film:
    """Build a new Film row from client or provider metadata."""
    return Film(
        kinopoisk_id=data.kinopoisk_id,
        title=data.title,
        original_title=data.original_title,
        year=data.year,
        year_end=data.year_end,
        poster_path=data.poster_url,
        genres=data.genres,
        runtime=data.runtime,
        description=data.description,
        rating_kp=data.rating_kp,
        rating_imdb=data.rating_imdb,
        is_series=data.is_series,
        episodes=data.episodes,
        episode_runtime=data.episode_runtime,
        countries=data.countries,
        age_rating=data.age_rating,
        votes_kp=data.votes_kp,
        imdb_id=data.imdb_id,
    )
