from uuid import UUID
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, EmailStr, field_validator, model_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class WorkspaceInput(Input):
    name: str = Field(min_length=1, max_length=200)


class MemberInput(Input):
    email: EmailStr


class ServiceInput(Input):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    keywords: list[str] = Field(default_factory=list, max_length=100)


class ProjectInput(Input):
    workspace_id: UUID
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=10000)
    industry: str = Field(default="", max_length=200)
    location: str = Field(default="", max_length=200)
    target_audience: str = Field(default="", max_length=10000)
    services: list[ServiceInput] = Field(default_factory=list, max_length=50)


class ProjectPatch(Input):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    industry: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    target_audience: str | None = Field(default=None, max_length=10000)
    status: Literal["ACTIVE", "PAUSED", "ARCHIVED"] | None = None
    services: list[ServiceInput] | None = Field(default=None, max_length=50)


class SourceInput(Input):
    platform: Literal[
        "YOUTUBE", "CUSTOM", "TELEGRAM_CHANNEL", "TELEGRAM_GROUP", "INSTAGRAM", "TIKTOK"
    ] = "CUSTOM"
    external_id: str = Field(min_length=1, max_length=500)
    name: str = Field(min_length=1, max_length=200)
    url: str = Field(default="", max_length=2000)

    @field_validator("url")
    @classmethod
    def safe_url(cls, value):
        if value and not value.startswith(("https://", "http://")):
            raise ValueError("URL должен начинаться с https://")
        return value

    @model_validator(mode="after")
    def normalize_account(self):
        from urllib.parse import urlsplit
        import re

        domains = {
            "TELEGRAM_CHANNEL": "t.me",
            "TELEGRAM_GROUP": "t.me",
            "INSTAGRAM": "instagram.com",
            "TIKTOK": "tiktok.com",
        }
        domain = domains.get(self.platform)
        if not domain:
            return self
        raw = self.external_id
        if "://" in raw:
            parsed = urlsplit(raw)
            if (
                parsed.scheme != "https"
                or parsed.hostname not in (domain, "www." + domain)
                or parsed.username
                or parsed.password
                or parsed.port
            ):
                raise ValueError("Укажите HTTPS-ссылку на выбранную платформу")
            raw = parsed.path.strip("/")
        raw = raw.removeprefix("@")
        pattern = (
            r"[A-Za-z][A-Za-z0-9_]{3,31}"
            if domain == "t.me"
            else r"[A-Za-z0-9_][A-Za-z0-9_.]{0,29}"
        )
        if not re.fullmatch(pattern, raw):
            raise ValueError("Укажите публичный username или ссылку на канал, группу или аккаунт")
        self.external_id = raw.lower()
        self.url = (
            "https://" + domain + "/" + ("@" if domain == "tiktok.com" else "") + self.external_id
        )
        return self


class SourcePatch(Input):
    status: Literal["ACTIVE", "PAUSED"]
