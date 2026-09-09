import json
import logging
from uuid import UUID
from sqlalchemy import select
import httpx
from app.models import (
    AutomationRule,
    AutomationExecution,
    Lead,
    Project,
    CommentAnalysis,
    Integration,
)
from app.repositories.base import Repository
from app.core.security import decrypt
from app.core.errors import AppError
from app.services.core import CoreService, serialize
from app.services.crm import CRMService
from app.services.integrations import validate_webhook


def matches(rule, lead, analysis):
    return (
        rule.is_active
        and lead.lead_score >= rule.min_lead_score
        and (not rule.temperature or rule.temperature == lead.temperature)
        and (not rule.intent or rule.intent == analysis.intent)
    )


class RuleService(CoreService):
    def list(self, workspace_id):
        self.workspace(workspace_id)
        projects = select(Project.id).where(Project.workspace_id == workspace_id)
        return [
            serialize(r)
            for r in self.repo.list(AutomationRule, AutomationRule.project_id.in_(projects))
        ]

    def create(self, data):
        project = self.project(data.project_id, True)
        iid = data.action_config.get("integration_id")
        if iid:
            try:
                iid = UUID(iid)
            except (ValueError, TypeError):
                raise AppError("INVALID_INTEGRATION", "Неверный ID интеграции", 422)
            integration = self.repo.one(
                Integration,
                Integration.id == iid,
                Integration.workspace_id == project.workspace_id,
                Integration.is_active.is_(True),
            )
            expected = "WEBHOOK" if data.action_type == "WEBHOOK" else "CRM"
            if not integration or integration.type != expected:
                raise AppError("INVALID_INTEGRATION", "Интеграция недоступна", 422)
        elif data.action_type == "WEBHOOK":
            raise AppError("INTEGRATION_REQUIRED", "Выберите webhook-интеграцию", 422)
        rule = self.repo.add(AutomationRule, **data.model_dump())
        self.db.commit()
        return serialize(rule)

    def rule(self, id):
        rule = self.repo.get(AutomationRule, id)
        if not rule:
            raise AppError("RULE_NOT_FOUND", "Правило не найдено", 404)
        self.project(rule.project_id, True)
        return rule

    def patch(self, id, data):
        rule = self.rule(id)
        rule.is_active = data.is_active
        self.db.commit()
        return serialize(rule)


class AutomationService:
    def __init__(self, db):
        self.db, self.repo = db, Repository(db)

    async def execute(self, lead_id):
        lead = self.db.scalar(select(Lead).where(Lead.id == lead_id).with_for_update())
        if not lead:
            return
        a = self.repo.one(CommentAnalysis, CommentAnalysis.comment_id == lead.comment_id)
        for rule in self.repo.list(
            AutomationRule,
            AutomationRule.project_id == lead.project_id,
            AutomationRule.is_active.is_(True),
        ):
            if not matches(rule, lead, a):
                continue
            execution = self.repo.one(
                AutomationExecution,
                AutomationExecution.rule_id == rule.id,
                AutomationExecution.lead_id == lead.id,
            )
            if execution and execution.status == "COMPLETED":
                continue
            if not execution:
                execution = self.repo.add(AutomationExecution, rule_id=rule.id, lead_id=lead.id)
            try:
                iid = rule.action_config.get("integration_id")
                if rule.action_type == "CREATE_CRM_LEAD":
                    await CRMService(self.db).sync(lead.id, UUID(iid) if iid else None)
                else:
                    project = self.repo.get(Project, lead.project_id)
                    integration = self.repo.one(
                        Integration,
                        Integration.id == UUID(iid),
                        Integration.workspace_id == project.workspace_id,
                        Integration.type == "WEBHOOK",
                        Integration.is_active.is_(True),
                    )
                    if not integration:
                        raise ValueError("Webhook integration unavailable")
                    url = validate_webhook(decrypt(integration.credentials_encrypted)["url"])
                    async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
                        response = await client.post(
                            url,
                            json=CRMService(self.db).payload(lead),
                            headers={"Idempotency-Key": str(execution.id)},
                        )
                        response.raise_for_status()
                execution.status = "COMPLETED"
                self.db.commit()
            except Exception as exc:
                self.db.rollback()
                execution = self.repo.one(
                    AutomationExecution,
                    AutomationExecution.rule_id == rule.id,
                    AutomationExecution.lead_id == lead_id,
                )
                if not execution:
                    execution = self.repo.add(AutomationExecution, rule_id=rule.id, lead_id=lead_id)
                execution.status = "FAILED"
                self.db.commit()
                logging.getLogger("leadradar").error(
                    json.dumps(
                        {
                            "event": "automation_failed",
                            "rule_id": str(rule.id),
                            "lead_id": str(lead_id),
                            "error_type": type(exc).__name__,
                        }
                    )
                )
                raise ConnectionError("Automation failed") from None
