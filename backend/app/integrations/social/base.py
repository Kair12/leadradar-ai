from abc import ABC, abstractmethod
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from urllib.parse import urlsplit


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
    url: str = ""
    published_at: datetime
    meta: dict = Field(default_factory=dict)

    @field_validator("url")
    @classmethod
    def validate_permalink(cls, value):
        if value:
            parsed = urlsplit(value)
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError("Comment permalink must be an HTTPS URL without credentials")
        return value


class SocialConnector(ABC):
    @abstractmethod
    async def validate_source(self, source): ...
    @abstractmethod
    async def fetch_posts(self, source) -> list[SocialPost]: ...
    @abstractmethod
    async def fetch_comments(self, post) -> list[SocialComment]: ...
