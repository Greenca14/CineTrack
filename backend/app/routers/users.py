from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.stats import UserStats
from app.schemas.user import PublicUser
from app.services.profile_service import get_public_profile
from app.services.stats_service import get_user_stats

router = APIRouter(prefix="/users", tags=["users"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/{username}", response_model=PublicUser)
async def read_public_profile(username: str, db: DbSession) -> PublicUser:
    return await get_public_profile(db, username)


@router.get("/{username}/stats", response_model=UserStats)
async def read_user_stats(username: str, db: DbSession) -> UserStats:
    return await get_user_stats(db, username)