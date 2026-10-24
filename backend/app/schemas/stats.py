from datetime import date

from pydantic import BaseModel


class GenreCount(BaseModel):
    name: str
    count: int


class DateCount(BaseModel):
    date: date
    count: int


class MonthCount(BaseModel):
    month: str
    count: int


class UserStats(BaseModel):
    total_films: int
    total_views: int
    average_rating: float | None
    top_genres: list[GenreCount]
    rating_distribution: dict[str, int]
    heatmap: list[DateCount]
    monthly: list[MonthCount]