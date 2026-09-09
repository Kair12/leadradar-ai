from abc import ABC, abstractmethod
from datetime import datetime
from pydantic import BaseModel, Field


class SocialPost(BaseModel):
    external_id: str
    url: str = ""
    title: str = ""
    content: str = ""
    author: str = ""
    published_at: datetime
    meta: dict = Field(default_factory=dict)


class SocialComment(BaseModel):
    external_id: str
    text: str
    author_username: str = ""
    author_name: str = ""
    author_profile_url: str = ""
    published_at: datetime
    meta: dict = Field(default_factory=dict)


class SocialConnector(ABC):
    @abstractmethod
    async def validate_source(self, source): ...
    @abstractmethod
    async def fetch_posts(self, source) -> list[SocialPost]: ...
    @abstractmethod
    async def fetch_comments(self, post) -> list[SocialComment]: ...
