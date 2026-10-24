from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.profile_repo import get_profile_counts, get_user_by_username
from app.schemas.user import PublicUser


async def get_public_profile(db: AsyncSession, username: str) -> PublicUser:
    user = await get_user_by_username(db, username)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    counts = await get_profile_counts(db, str(user.id))
    return PublicUser(
        id=str(user.id),
        username=user.username,
        avatar_url=user.avatar_url,
        bio=user.bio,
        created_at=user.created_at,
        **counts,
    )