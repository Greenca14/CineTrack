from datetime import date
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import CurrentUser
from app.db.models.entry import Entry
from app.db.models.film import Film
from app.db.session import get_db
from app.schemas.entry import (
    EntryCreate,
    EntryImportResponse,
    EntryListResponse,
    EntryRead,
    EntryUpdate,
)
from app.schemas.film import FilmSearchItem
from app.services.entry_service import (
    CsvImportConflictError,
    CsvImportError,
    DuplicateEntryError,
    EntryNotFoundError,
    create_entry,
    delete_entry,
    get_user_entries,
    import_entries_csv,
    stream_user_entries_csv,
    update_entry,
)

router = APIRouter(prefix="/entries", tags=["entries"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


def _to_entry_read(entry: Entry) -> EntryRead:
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


def _raise_entry_error(exc: Exception) -> None:
    if isinstance(exc, EntryNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entry not found",
        ) from exc
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="An entry for this film and date already exists",
    ) from exc


@router.get("", response_model=EntryListResponse)
async def read_entries(
    current_user: CurrentUser,
    db: DbSession,
    watched_from: date | None = None,
    watched_to: date | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> EntryListResponse:
    if watched_from and watched_to and watched_from > watched_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="watched_from must be before or equal to watched_to",
        )
    entries, total = await get_user_entries(
        db, str(current_user.id), watched_from, watched_to, limit, offset
    )
    return EntryListResponse(
        results=[_to_entry_read(entry) for entry in entries],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/export", response_class=StreamingResponse)
async def export_entries(
    current_user: CurrentUser,
    db: DbSession,
    watched_from: date | None = None,
    watched_to: date | None = None,
) -> StreamingResponse:
    if watched_from and watched_to and watched_from > watched_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="watched_from must be before or equal to watched_to",
        )
    return StreamingResponse(
        stream_user_entries_csv(
            db, str(current_user.id), watched_from, watched_to
        ),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="cinetrack-diary.csv"'
        },
    )


@router.post("/import", response_model=EntryImportResponse)
async def import_entries(
    current_user: CurrentUser,
    db: DbSession,
    file: Annotated[UploadFile, File()],
) -> EntryImportResponse:
    max_bytes = 5 * 1024 * 1024
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="CSV file must not exceed 5 MiB",
        )
    try:
        imported, skipped, rows = await import_entries_csv(
            db, str(current_user.id), content
        )
    except CsvImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except CsvImportConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Import conflicted with another diary update; retry the request",
        ) from exc
    return EntryImportResponse(imported=imported, skipped=skipped, rows=rows)


@router.post("", response_model=EntryRead, status_code=status.HTTP_201_CREATED)
async def create_diary_entry(
    data: EntryCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> EntryRead:
    try:
        entry = await create_entry(db, str(current_user.id), data)
    except DuplicateEntryError as exc:
        _raise_entry_error(exc)
    return _to_entry_read(entry)


@router.patch("/{entry_id}", response_model=EntryRead)
async def patch_diary_entry(
    entry_id: str,
    data: EntryUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> EntryRead:
    try:
        entry = await update_entry(db, str(current_user.id), entry_id, data)
    except (EntryNotFoundError, DuplicateEntryError) as exc:
        _raise_entry_error(exc)
    return _to_entry_read(entry)


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_diary_entry(
    entry_id: str,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    try:
        await delete_entry(db, str(current_user.id), entry_id)
    except EntryNotFoundError as exc:
        _raise_entry_error(exc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)