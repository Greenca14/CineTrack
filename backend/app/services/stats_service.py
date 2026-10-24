from collections import Counter
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.entry import Entry
from app.repositories.profile_repo import get_user_by_username
from app.repositories.stats_repo import get_user_entries_for_stats
from app.schemas.stats import DateCount, GenreCount, MonthCount, UserStats


def _month_key(value: date) -> str:
    return f"{value.year:04d}-{value.month:02d}"


def _month_range(start: date, end: date):
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        yield f"{year:04d}-{month:02d}"
        if month == 12:
            year, month = year + 1, 1
        else:
            month += 1


def _genre_names(value: object) -> set[str]:
    if not isinstance(value, list):
        return set()
    names = set()
    for item in value:
        if isinstance(item, str) and item.strip():
            names.add(item.strip())
        elif isinstance(item, dict) and isinstance(item.get("name"), str):
            names.add(item["name"].strip())
    return names


def _build_stats(entries: list[Entry]) -> UserStats:
    ratings = [entry.rating for entry in entries if entry.rating is not None]
    rating_distribution = {str(rating): 0 for rating in range(1, 11)}
    for rating in ratings:
        rating_distribution[str(rating)] += 1

    genre_counts: Counter[str] = Counter()
    day_counts: Counter[date] = Counter()
    month_counts: Counter[str] = Counter()
    film_ids = set()
    for entry in entries:
        film_ids.add(entry.film_id)
        day_counts[entry.watched_at] += 1
        month_counts[_month_key(entry.watched_at)] += 1
        for genre in _genre_names(entry.film.genres):
            genre_counts[genre] += 1

    monthly = []
    if entries:
        for month in _month_range(entries[0].watched_at, entries[-1].watched_at):
            monthly.append(MonthCount(month=month, count=month_counts[month]))

    average_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
    return UserStats(
        total_films=len(film_ids),
        total_views=len(entries),
        average_rating=average_rating,
        top_genres=[
            GenreCount(name=name, count=count)
            for name, count in sorted(
                genre_counts.items(),
                key=lambda item: (-item[1], item[0].casefold()),
            )[:5]
        ],
        rating_distribution=rating_distribution,
        heatmap=[
            DateCount(date=watched_on, count=count)
            for watched_on, count in sorted(day_counts.items())
        ],
        monthly=monthly,
    )


async def get_user_stats(db: AsyncSession, username: str) -> UserStats:
    user = await get_user_by_username(db, username)
    if user is None:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    entries = await get_user_entries_for_stats(db, str(user.id))
    return _build_stats(entries)