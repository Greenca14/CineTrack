from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import CurrentUser, get_redis
from app.db.session import get_db
from app.services.year_card_service import get_year_card

router = APIRouter(prefix="/me", tags=["profile"])
DbSession = Annotated[AsyncSession, Depends(get_db)]
RedisClient = Annotated[Redis, Depends(get_redis)]


@router.get("/year-card", response_class=Response)
async def read_year_card(
    current_user: CurrentUser,
    db: DbSession,
    redis: RedisClient,
    year: Annotated[int, Query(ge=1900, le=9998)],
) -> Response:
    image_data = await get_year_card(db, redis, str(current_user.id), year)
    return Response(
        content=image_data,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="cinetrack-{year}.png"'},
    )