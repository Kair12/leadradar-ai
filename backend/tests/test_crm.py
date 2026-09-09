import asyncio
from uuid import UUID
from sqlalchemy import select, func
from test_foundation import register
from test_core import setup_project
from app.services.ingestion import IngestionService
from app.services.analysis import AIAnalysisService
from app.services.crm import CRMService
from app.services.automation import AutomationService, matches
from app.models import Integration, Lead, AutomationExecution
from app.core.security import encrypt, decrypt


def test_crm_automation_encryption(client):
    h = register(client)
    w, p = setup_project(client, h)
    i = client.post(
        "/api/v1/integrations",
        headers=h,
        json={
            "workspace_id": w["id"],
            "provider": "mock",
            "credentials": {"secret": "not-plaintext"},
        },
    )
    assert i.status_code == 201, i.text
    assert "credentials" not in i.text
    rule = client.post(
        "/api/v1/automations",
        headers=h,
        json={
            "project_id": p["id"],
            "name": "Hot to CRM",
            "min_lead_score": 80,
            "temperature": "HOT",
            "action_config": {"integration_id": i.json()["id"]},
        },
    )
    assert rule.status_code == 201, rule.text
    s = client.post(
        "/api/v1/projects/" + p["id"] + "/sources",
        headers=h,
        json={"name": "Demo", "external_id": "demo"},
    ).json()
    with client.db_factory() as db:
        integration = db.get(Integration, UUID(i.json()["id"]))
        assert "not-plaintext" not in str(integration.credentials_encrypted)
        assert decrypt(integration.credentials_encrypted)["secret"] == "not-plaintext"
        ids = asyncio.run(IngestionService(db).sync_source(UUID(s["id"])))
        lead = asyncio.run(AIAnalysisService(db).analyze_comment(ids[0]))
        assert lead.temperature == "HOT"
        asyncio.run(AutomationService(db).execute(lead.id))
        db.refresh(lead)
        assert lead.crm_external_id == "mock-" + str(lead.id)
        asyncio.run(AutomationService(db).execute(lead.id))
        assert db.scalar(select(func.count()).select_from(AutomationExecution)) == 1
        assert CRMService(db).payload(lead)["phone"] is None
        assert CRMService(db).payload(lead)["email"] is None
        assert asyncio.run(CRMService(db).sync(lead.id)) == lead.crm_external_id
