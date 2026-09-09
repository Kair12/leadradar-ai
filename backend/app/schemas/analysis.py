from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Intent = Literal[
    "NO_INTENT",
    "INFORMATION",
    "GENERAL_INTEREST",
    "PRICE_INQUIRY",
    "PRODUCT_SEARCH",
    "SERVICE_SEARCH",
    "RECOMMENDATION_REQUEST",
    "BUYING_INTENT",
    "COMPARISON",
    "COMPLAINT",
    "COMPETITOR_MENTION",
    "OTHER",
]
Temperature = Literal["COLD", "WARM", "HOT"]
LeadStatus = Literal["NEW", "REVIEWED", "CONTACTED", "QUALIFIED", "WON", "LOST", "IGNORED"]


class Signals(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    commercial_intent: bool
    service_match: bool
    location_match: bool
    urgency_signal: bool
    budget_signal: bool


class AnalysisOutput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    language: str = Field(max_length=20)
    is_spam: bool
    is_relevant: bool
    is_lead: bool
    intent: Intent
    intent_confidence: float = Field(ge=0, le=1)
    urgency: Literal["UNKNOWN", "LOW", "MEDIUM", "HIGH"]
    product: str | None = Field(max_length=500)
    location: str | None = Field(max_length=200)
    budget_text: str | None = Field(max_length=500)
    sentiment: Literal["NEUTRAL", "POSITIVE", "NEGATIVE"]
    reason: str = Field(min_length=1, max_length=1000)
    signals: Signals
