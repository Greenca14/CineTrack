from datetime import datetime

from pydantic import BaseModel

from app.schemas.entry import EntryRead


class FollowResponse(BaseModel):
    username: str
    created_at: datetime


class FollowStatus(BaseModel):
    username: str
    is_following: bool


class FeedItem(BaseModel):
    username: str
    entry: EntryRead


class FeedResponse(BaseModel):
    results: list[FeedItem]
    limit: int
    offset: int