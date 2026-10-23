from datetime import datetime

from pydantic import BaseModel, model_validator

from app.db.models.user_film import FilmStatus
from app.schemas.film import FilmSearchItem


class UserFilmCreate(BaseModel):
    film: FilmSearchItem
    status: FilmStatus = FilmStatus.PLANNED
    is_favorite: bool = False


class WatchlistCreate(BaseModel):
    film: FilmSearchItem


class UserFilmUpdate(BaseModel):
    status: FilmStatus | None = None
    is_favorite: bool | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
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