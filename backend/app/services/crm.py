from app.integrations.social.links import comment_link
from sqlalchemy import select
from app.models import Lead, Project, Integration, Comment, CommentAnalysis, Post, Source, now
from app.repositories.base import Repository
from app.core.security import decrypt
from app.integrations.crm.mock import MockCRMConnector
from app.integrations.crm.bitrix24 import Bitrix24Connector


def crm_connector(integration=None):
    if integration is None or integration.provider == "mock":
        return MockCRMConnector()
    if integration.provider == "bitrix24":
        return Bitrix24Connector(decrypt(integration.credentials_encrypted)["webhook_url"])
    raise ValueError("Unsupported CRM")


class CRMService:
    def __init__(self, db):
        self.db, self.repo = db, Repository(db)

    def payload(self, lead):
        c = self.repo.get(Comment, lead.comment_id)
        a = self.repo.one(CommentAnalysis, CommentAnalysis.comment_id == c.id)
        p = self.repo.get(Post, c.post_id)
        s = self.repo.get(Source, p.source_id)
        return {
            "id": str(lead.id),
            "username": c.author_username,
            "author_name": c.author_name,
            "profile_url": c.author_profile_url,
            "platform": s.platform,
            "comment": c.text,
            "post_url": p.url,
            "comment_url": comment_link(c, p, s),
            "intent": a.intent,
            "lead_score": lead.lead_score,
            "temperature": lead.temperature,
            "product": a.product,
            "location": a.location,
            "budget": a.budget_text,
            "urgency": a.urgency,
            "reason": a.reason,
            "phone": None,
            "email": None,
        }

    async def sync(self, lead_id, integration_id=None):
        lead = self.db.scalar(select(Lead).where(Lead.id == lead_id).with_for_update())
        if not lead:
            raise ValueError("Lead not found")
        project = self.repo.get(Project, lead.project_id)
        if integration_id:
            integration = self.repo.one(
                Integration,
                Integration.id == integration_id,
                Integration.workspace_id == project.workspace_id,
                Integration.type == "CRM",
                Integration.is_active.is_(True),
            )
            if not integration:
                raise ValueError("CRM integration unavailable")
        else:
            integrations = self.repo.list(
                Integration,
                Integration.workspace_id == project.workspace_id,
                Integration.type == "CRM",
                Integration.is_active.is_(True),
            )
            integration = next(
                (i for i in integrations if i.provider == "bitrix24"),
                next(iter(integrations), None),
            )
        provider = integration.provider if integration else "mock"
        if lead.crm_external_id:
            if lead.crm_provider != provider:
                raise ValueError("Lead already synced to another CRM")
            return lead.crm_external_id
        external_id = await crm_connector(integration).create_lead(self.payload(lead))
        lead.crm_provider = provider
        lead.crm_external_id = external_id
        lead.crm_synced_at = now()
        self.db.commit()
        return external_id
