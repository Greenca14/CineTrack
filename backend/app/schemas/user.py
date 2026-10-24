from datetime import datetime

from pydantic import BaseModel, ConfigDict


class PublicUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    avatar_url: str | None
    bio: str | None
    created_at: datetime
    followers_count: int
    following_count: int
    total_films: int