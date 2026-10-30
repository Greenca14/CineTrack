from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.schemas.film import FilmSearchItem


class EntryCreate(BaseModel):
    film: FilmSearchItem
    rating: int | None = Field(default=None, ge=1, le=10)
    review: str | None = Field(default=None, max_length=10000)
    watched_at: date
    is_rewatch: bool = False


class EntryUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=10)
    review: str | None = Field(default=None, max_length=10000)
    watched_at: date | None = None
    is_rewatch: bool | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if "watched_at" in self.model_fields_set and self.watched_at is None:
            raise ValueError("watched_at cannot be null")
        if "is_rewatch" in self.model_fields_set and self.is_rewatch is None:
            raise ValueError("is_rewatch cannot be null")
        return self


class EntryRead(BaseModel):
    id: str
    film: FilmSearchItem
    rating: int | None
    review: str | None
    watched_at: date
    is_rewatch: bool


class EntryListResponse(BaseModel):
    results: list[EntryRead]
    total: int
    limit: int
    offset: int


class EntryImportResponse(BaseModel):
    imported: int
    skipped: int
    rows: int