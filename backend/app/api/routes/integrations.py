from uuid import UUID
from fastapi import APIRouter, Depends
from app.api.deps import current_user
from app.core.database import get_db
from app.core.config import settings
from app.schemas.integrations import IntegrationInput, RuleInput, RulePatch
from app.services.integrations import IntegrationService
from app.services.automation import RuleService

router = APIRouter(tags=["Integrations and automation"])


def integrations(db=Depends(get_db), user=Depends(current_user)):
    return IntegrationService(db, user)


def rules(db=Depends(get_db), user=Depends(current_user)):
    return RuleService(db, user)


@router.get("/integrations")
def list_integrations(workspace_id: UUID, s=Depends(integrations)):
    return s.list(workspace_id)


@router.post("/integrations", status_code=201)
async def create_integration(data: IntegrationInput, s=Depends(integrations)):
    return await s.create(data)


@router.delete("/integrations/{id}")
def delete_integration(id: UUID, s=Depends(integrations)):
    return s.remove(id)


@router.get("/providers")
def providers(user=Depends(current_user)):
    return {
        "ai": {
            "provider": settings.ai_provider,
            "model": settings.ai_model if settings.ai_provider != "mock" else "mock-rules-v1",
        },
        "youtube": {"configured": bool(settings.youtube_api_key)},
        "crm_default": "mock",
    }


@router.get("/automations")
def list_rules(workspace_id: UUID, s=Depends(rules)):
    return s.list(workspace_id)


@router.post("/automations", status_code=201)
def create_rule(data: RuleInput, s=Depends(rules)):
    return s.create(data)


@router.patch("/automations/{id}")
def patch_rule(id: UUID, data: RulePatch, s=Depends(rules)):
    return s.patch(id, data)


@router.delete("/automations/{id}")
def delete_rule(id: UUID, s=Depends(rules)):
    return s.delete(s.rule(id))
