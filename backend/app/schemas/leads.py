from uuid import UUID
from datetime import datetime
from pydantic import Field, model_validator
from app.schemas.core import Input
from app.schemas.analysis import LeadStatus, Temperature, Intent


class LeadPatch(Input):
    status: LeadStatus | None = None
    notes: str | None = Field(default=None, max_length=10000)
    assigned_to: UUID | None = None


class LeadFilters(Input):
    workspace_id: UUID | None = None
    project_id: UUID | None = None
    status: LeadStatus | None = None
    temperature: Temperature | None = None
    min_score: int = Field(default=0, ge=0, le=100)
    max_score: int = Field(default=100, ge=0, le=100)
    platform: str | None = Field(default=None, max_length=20)
    intent: Intent | None = None
    location: str | None = Field(default=None, max_length=200)
    search: str | None = Field(default=None, max_length=200)
    date_from: datetime | None = None
    date_to: datetime | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=25, ge=1, le=100)

    @model_validator(mode="after")
    def valid_ranges(self):
        if self.min_score > self.max_score:
            raise ValueError("Минимальный score больше максимального")
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("Неверный диапазон дат")
        return self
