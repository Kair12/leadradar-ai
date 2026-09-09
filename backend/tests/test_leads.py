import asyncio
from uuid import UUID
from test_foundation import register
from test_core import setup_project
from app.services.ingestion import IngestionService
from app.services.analysis import AIAnalysisService


def test_filters_dashboard_and_access(client):
    h = register(client)
    w, p = setup_project(client, h)
    s = client.post(
        "/api/v1/projects/" + p["id"] + "/sources",
        headers=h,
        json={"name": "Demo", "external_id": "demo"},
    ).json()
    with client.db_factory() as db:
        ids = asyncio.run(IngestionService(db).sync_source(UUID(s["id"])))
        for id in ids:
            asyncio.run(AIAnalysisService(db).analyze_comment(id))
    r = client.get("/api/v1/leads?temperature=HOT&page_size=2", headers=h)
    assert r.status_code == 200, r.text
    assert len(r.json()["items"]) == 2
    assert all(l["lead_score"] >= 80 for l in r.json()["items"])
    lead = r.json()["items"][0]
    assert (
        client.patch(
            "/api/v1/leads/" + lead["id"],
            headers=h,
            json={"status": "QUALIFIED", "notes": "Позвонить после публичного ответа"},
        ).json()["status"]
        == "QUALIFIED"
    )
    assert client.get("/api/v1/leads?min_score=101", headers=h).status_code == 422
    d = client.get("/api/v1/dashboard", headers=h).json()
    assert d["processed_comments"] == 16
    assert d["hot_leads"] > 0
    assert len(d["by_date"]) == 14
    outsider = register(client, "outside@example.com")
    assert client.get("/api/v1/leads/" + lead["id"], headers=outsider).status_code == 404
    assert client.get("/api/v1/dashboard", headers=outsider).json()["total_leads"] == 0
