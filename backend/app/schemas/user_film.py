from datetime import date, datetime

from pydantic import BaseModel, Field, model_validator

from app.db.models.user_film import FilmStatus
from app.schemas.film import FilmSearchItem


class UserFilmCreate(BaseModel):
    film: FilmSearchItem
    status: FilmStatus = FilmStatus.PLANNED
    is_favorite: bool = False
    watched_at: date | None = None
    rating: int | None = Field(default=None, ge=1, le=10)
    review: str | None = Field(default=None, max_length=10000)
    is_rewatch: bool | None = None

    @model_validator(mode="after")
    def validate_watch_data(self):
        has_watch_details = any(
            value is not None
            for value in (self.watched_at, self.rating, self.review, self.is_rewatch)
        )
        if self.status == FilmStatus.WATCHED and self.watched_at is None:
            raise ValueError("watched_at is required when status is watched")
        if self.status != FilmStatus.WATCHED and has_watch_details:
            raise ValueError("Watch details require status to be watched")
        return self


class WatchlistCreate(BaseModel):
    film: FilmSearchItem


class UserFilmUpdate(BaseModel):
    status: FilmStatus | None = None
    is_favorite: bool | None = None
    watched_at: date | None = None
    rating: int | None = Field(default=None, ge=1, le=10)
    review: str | None = Field(default=None, max_length=10000)
    is_rewatch: bool | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        non_nullable_fields = {
            "status",
            "is_favorite",
            "watched_at",
            "is_rewatch",
        }
        for field in self.model_fields_set & non_nullable_fields:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        watch_fields = {"watched_at", "rating", "review", "is_rewatch"}
        has_watch_fields = bool(self.model_fields_set & watch_fields)
        if "status" in self.model_fields_set:
            if self.status == FilmStatus.WATCHED and self.watched_at is None:
                raise ValueError("watched_at is required when status is watched")
            if self.status != FilmStatus.WATCHED and has_watch_fields:
                raise ValueError("Watch details require status to be watched")
        elif has_watch_fields:
            raise ValueError("status is required when providing watch details")
        return self


class UserFilmRead(BaseModel):
    id: str
    film: FilmSearchItem
    status: FilmStatus
    is_favorite: bool
    created_at: datetime
    updated_at: datetime


class UserFilmListResponse(BaseModel):
    results: list[UserFilmRead]
    total: int
    limit: int
    offset: int