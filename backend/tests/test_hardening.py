import asyncio
from uuid import UUID
from types import SimpleNamespace
import pytest
from sqlalchemy import select, func
from test_foundation import register
from test_core import setup_project
from app.models import Lead, Comment, CommentAnalysis, Post, Source, Job, AutomationExecution
from app.services.ingestion import IngestionService
from app.services.analysis import AIAnalysisService
from app.services.crm import CRMService
from app.services.automation import matches
from app.integrations.crm.bitrix24 import validate_bitrix_url
from app.services.integrations import validate_webhook


def test_background_workflow_and_recovery(client, monkeypatch):
    from app.tasks import pipeline
    import app.services.jobs as jobs

    monkeypatch.setattr(pipeline, "SessionLocal", client.db_factory)
    dispatched = []
    monkeypatch.setattr(jobs, "dispatch", lambda id: dispatched.append(id))
    h = register(client)
    w, p = setup_project(client, h)
    rule = client.post(
        "/api/v1/automations",
        headers=h,
        json={
            "project_id": p["id"],
            "name": "Hot to CRM",
            "min_lead_score": 80,
            "temperature": "HOT",
        },
    )
    assert rule.status_code == 201
    s = client.post(
        "/api/v1/projects/" + p["id"] + "/sources",
        headers=h,
        json={"name": "Demo", "external_id": "demo"},
    ).json()
    r = client.post("/api/v1/sources/" + s["id"] + "/sync", headers=h)
    assert r.status_code == 202 and len(dispatched) == 1
    # API returns before any comments are fetched.
    with client.db_factory() as db:
        assert db.scalar(select(func.count()).select_from(Comment)) == 0
    original = CRMService.sync
    calls = []

    async def fail_once(self, *args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise ConnectionError("Simulated CRM outage")
        return await original(self, *args, **kwargs)

    monkeypatch.setattr(CRMService, "sync", fail_once)
    pipeline.run_job(r.json()["job_id"])
    assert client.get("/api/v1/jobs/" + r.json()["job_id"], headers=h).json()["status"] == "FAILED"
    # Retrying recovers the AI -> automation handoff, including already processed comments.
    pipeline.run_job(r.json()["job_id"])
    assert (
        client.get("/api/v1/jobs/" + r.json()["job_id"], headers=h).json()["status"] == "COMPLETED"
    )
    with client.db_factory() as db:
        hot = list(db.scalars(select(Lead).where(Lead.temperature == "HOT")))
        assert hot and all(l.crm_external_id for l in hot)
        assert db.scalar(select(func.count()).select_from(Comment)) == 16
        assert not db.scalar(
            select(func.count())
            .select_from(AutomationExecution)
            .where(AutomationExecution.status == "FAILED")
        )
    outsider = register(client, "outsider@example.com")
    assert client.get("/api/v1/jobs/" + r.json()["job_id"], headers=outsider).status_code == 404
    assert client.post("/api/v1/sources/" + s["id"] + "/sync", headers=outsider).status_code == 404


def test_failed_comment_does_not_break_batch(client):
    h = register(client)
    w, p = setup_project(client, h)
    s = client.post(
        "/api/v1/projects/" + p["id"] + "/sources",
        headers=h,
        json={"name": "Demo", "external_id": "demo"},
    ).json()

    class InvalidProvider:
        model_name = "invalid"

        async def analyze_comment(self, context):
            return "{"

    with client.db_factory() as db:
        ids = asyncio.run(IngestionService(db).sync_source(UUID(s["id"])))
        assert asyncio.run(AIAnalysisService(db, InvalidProvider()).analyze_comment(ids[0])) is None
        assert db.get(Comment, ids[0]).processing_status == "FAILED"
        assert asyncio.run(AIAnalysisService(db).analyze_comment(ids[1])) is not None
        assert db.get(Comment, ids[1]).processing_status == "PROCESSED"
        assert asyncio.run(AIAnalysisService(db).analyze_comment(ids[0])) is not None


def test_ssrf_validation(monkeypatch):
    for url in [
        "http://localhost/rest/1/key",
        "https://127.0.0.1/rest/1/key",
        "https://evil.test/rest/1/key",
        "https://company.bitrix24.com.evil.test/rest/1/key",
        "https://user:pass@company.bitrix24.com/rest/1/key",
    ]:
        with pytest.raises(ValueError):
            validate_bitrix_url(url)
    assert validate_bitrix_url("https://company.bitrix24.kz/rest/1/key").endswith("/")
    monkeypatch.setenv("WEBHOOK_ALLOWED_HOSTS", "hooks.example.com")
    with pytest.raises(ValueError):
        validate_webhook("https://localhost/collect")
    assert validate_webhook("https://hooks.example.com/collect")


def test_refresh_csrf_password_and_cascade(client):
    h = register(client)
    w, p = setup_project(client, h)
    assert (
        client.post("/api/v1/auth/refresh", headers={"Origin": "https://evil.example"}).status_code
        == 403
    )
    bad = client.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.com", "password": "123", "full_name": "Test"},
    )
    assert bad.status_code == 422 and "123" not in bad.text
    s = client.post(
        "/api/v1/projects/" + p["id"] + "/sources",
        headers=h,
        json={"name": "Demo", "external_id": "demo"},
    ).json()
    with client.db_factory() as db:
        ids = asyncio.run(IngestionService(db).sync_source(UUID(s["id"])))
        asyncio.run(AIAnalysisService(db).analyze_comment(ids[0]))
    assert client.delete("/api/v1/workspaces/" + w["id"], headers=h).status_code == 200
    with client.db_factory() as db:
        for model in (Source, Post, Comment, CommentAnalysis, Lead):
            assert db.scalar(select(func.count()).select_from(model)) == 0


def test_rule_conditions():
    rule = SimpleNamespace(
        is_active=True, min_lead_score=80, temperature="HOT", intent="BUYING_INTENT"
    )
    lead = SimpleNamespace(lead_score=95, temperature="HOT")
    assert matches(rule, lead, SimpleNamespace(intent="BUYING_INTENT"))
    assert not matches(rule, lead, SimpleNamespace(intent="PRICE_INQUIRY"))
    rule.is_active = False
    assert not matches(rule, lead, SimpleNamespace(intent="BUYING_INTENT"))
