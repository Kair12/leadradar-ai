from uuid import UUID
from typing import Literal
from pydantic import Field, model_validator
from app.schemas.core import Input
from app.schemas.analysis import Temperature, Intent


class IntegrationInput(Input):
    workspace_id: UUID
    type: Literal["CRM", "WEBHOOK"] = "CRM"
    provider: Literal["mock", "bitrix24", "webhook"]
    credentials: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def match_type(self):
        if (self.type == "WEBHOOK") != (self.provider == "webhook"):
            raise ValueError("Неверный тип интеграции")
        return self


class RuleInput(Input):
    project_id: UUID
    name: str = Field(min_length=1, max_length=200)
    is_active: bool = True
    min_lead_score: int = Field(default=80, ge=0, le=100)
    temperature: Temperature | None = None
    intent: Intent | None = None
    action_type: Literal["CREATE_CRM_LEAD", "WEBHOOK"] = "CREATE_CRM_LEAD"
    action_config: dict = Field(default_factory=dict)


class RulePatch(Input):
    is_active: bool
