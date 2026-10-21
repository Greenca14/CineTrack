from typing import Literal

from pydantic import BaseModel


class FilmSearchItem(BaseModel):
    kinopoisk_id: int
    title: str
    original_title: str | None = None
    year: int | None = None
    poster_url: str | None = None
    genres: list[str] = []
    runtime: int | None = None
    description: str | None = None
    rating_kp: float | None = None
    rating_imdb: float | None = None


class FilmSearchResponse(BaseModel):
    results: list[FilmSearchItem]
    total_pages: int
    source: Literal["poiskkino", "cache"]