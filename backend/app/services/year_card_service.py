import base64
import io
import logging
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.year_card_repo import (
    get_year_entries,
    get_year_summary_values,
)

logger = logging.getLogger(__name__)
YEAR_CARD_CACHE_TTL_SECONDS = 24 * 60 * 60
CARD_SIZE = (1200, 630)


@dataclass(frozen=True)
class YearCardSummary:
    total_views: int
    total_films: int
    average_rating: float | None
    total_hours: float
    top_films: list[tuple[str, int]]
    top_genres: list[tuple[str, int]]


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        ]
    )
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default(size=size)


async def _build_summary(
    db: AsyncSession, user_id: str, year: int
) -> YearCardSummary:
    total_views, total_films, average_rating, total_minutes = (
        await get_year_summary_values(db, user_id, year)
    )
    entries = await get_year_entries(db, user_id, year)
    film_counts: Counter[str] = Counter()
    genre_counts: Counter[str] = Counter()
    for entry, film in entries:
        film_counts[film.title] += 1
        genres = film.genres if isinstance(film.genres, list) else []
        for genre in genres:
            if isinstance(genre, str) and genre.strip():
                genre_counts[genre.strip()] += 1
            elif isinstance(genre, dict) and isinstance(genre.get("name"), str):
                genre_counts[genre["name"].strip()] += 1

    top_films = sorted(film_counts.items(), key=lambda item: (-item[1], item[0].casefold()))[:5]
    top_genres = sorted(genre_counts.items(), key=lambda item: (-item[1], item[0].casefold()))[:4]
    return YearCardSummary(
        total_views=total_views,
        total_films=total_films,
        average_rating=average_rating,
        total_hours=round(total_minutes / 60, 1),
        top_films=top_films,
        top_genres=top_genres,
    )


def _fit_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> str:
    if draw.textlength(text, font=font) <= max_width:
        return text
    while text and draw.textlength(f"{text}...", font=font) > max_width:
        text = text[:-1]
    return f"{text.rstrip()}..."


def render_year_card(year: int, summary: YearCardSummary) -> bytes:
    image = Image.new("RGB", CARD_SIZE, "#10191a")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, CARD_SIZE[0], 10), fill="#d4a84f")
    draw.ellipse((970, -180, 1320, 170), fill="#173a36")
    draw.ellipse((1015, -135, 1275, 125), fill="#23524b")

    small_font = _font(17, bold=True)
    title_font = _font(54, bold=True)
    metric_font = _font(34, bold=True)
    body_font = _font(20)
    section_font = _font(15, bold=True)

    draw.text((64, 46), "CINETRACK  /  YEAR IN REVIEW", font=small_font, fill="#82b8a7")
    draw.text((60, 75), str(year), font=title_font, fill="#f4f0e6")

    metrics = [
        ("VIEWS", str(summary.total_views)),
        ("FILMS", str(summary.total_films)),
        ("HOURS", f"{summary.total_hours:g}"),
        (
            "AVG RATING",
            f"{summary.average_rating:.1f}" if summary.average_rating is not None else "-",
        ),
    ]
    metric_xs = (64, 310, 556, 802)
    for x, (label, value) in zip(metric_xs, metrics, strict=True):
        draw.rounded_rectangle((x, 180, x + 220, 280), radius=12, fill="#1a2928")
        draw.text((x + 18, 194), label, font=section_font, fill="#90a7a0")
        draw.text((x + 18, 220), value, font=metric_font, fill="#f4f0e6")

    draw.text((64, 318), "MOST WATCHED", font=small_font, fill="#d4a84f")
    draw.text((664, 318), "TOP GENRES", font=small_font, fill="#d4a84f")
    for index, (title, count) in enumerate(summary.top_films):
        y = 360 + index * 43
        draw.text((66, y), f"{index + 1:02d}", font=body_font, fill="#82b8a7")
        name = _fit_text(draw, title, body_font, 420)
        draw.text((116, y), name, font=body_font, fill="#f4f0e6")
        draw.text((570, y), str(count), font=body_font, fill="#90a7a0", anchor="ra")

    for index, (genre, count) in enumerate(summary.top_genres):
        y = 360 + index * 58
        draw.rounded_rectangle((664, y, 1136, y + 42), radius=8, fill="#1a2928")
        draw.text((682, y + 9), _fit_text(draw, genre, body_font, 310), font=body_font, fill="#f4f0e6")
        draw.text((1116, y + 9), str(count), font=body_font, fill="#82b8a7", anchor="ra")

    draw.text((64, 590), "A year of films, remembered.", font=body_font, fill="#90a7a0")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


async def get_year_card(
    db: AsyncSession, redis: Redis, user_id: str, year: int
) -> bytes:
    cache_key = f"yearcard:{user_id}:{year}"
    try:
        cached = await redis.get(cache_key)
        if cached:
            try:
                return base64.b64decode(cached, validate=True)
            except (ValueError, TypeError):
                logger.warning("Ignoring malformed year-card cache entry")
    except RedisError as exc:
        logger.warning("Year-card cache read failed: %s", type(exc).__name__)

    summary = await _build_summary(db, user_id, year)
    image_data = render_year_card(year, summary)
    try:
        await redis.set(
            cache_key,
            base64.b64encode(image_data).decode("ascii"),
            ex=YEAR_CARD_CACHE_TTL_SECONDS,
        )
    except RedisError as exc:
        logger.warning("Year-card cache write failed: %s", type(exc).__name__)
    return image_data