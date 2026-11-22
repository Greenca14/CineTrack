from datetime import date
from typing import Literal

from pydantic import BaseModel


class FilmSearchItem(BaseModel):
    kinopoisk_id: int
    title: str
    original_title: str | None = None
    year: int | None = None
    year_end: int | None = None
    poster_url: str | None = None
    genres: list[str] = []
    runtime: int | None = None
    description: str | None = None
    rating_kp: float | None = None
    rating_imdb: float | None = None
    # Series metadata: some titles are TV shows, and the provider reports the
    # episode duration separately from the episode count.
    is_series: bool = False
    episodes: int | None = None
    episode_runtime: int | None = None
    countries: list[str] = []
    age_rating: int | None = None
    votes_kp: int | None = None
    imdb_id: str | None = None
    slogan: str | None = None


class FilmDetails(FilmSearchItem):
    """Extended film card served by GET /films/{kinopoisk_id}."""

    rating_mpaa: str | None = None
    backdrop_url: str | None = None
    budget: str | None = None
    fees_world: str | None = None
    premiere_world: date | None = None
    premiere_russia: date | None = None
    top250: int | None = None
    awards_count: int | None = None
    seasons_count: int | None = None
    directors: list[str] = []
    actors: list[str] = []


class FilmSearchResponse(BaseModel):
    results: list[FilmSearchItem]
    total_pages: int
    source: Literal["poiskkino", "cache"]
