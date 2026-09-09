import asyncio
from uuid import UUID
from sqlalchemy import select, func
from test_foundation import register
from test_core import setup_project
from app.models import Source, Comment, Post
from app.services.ingestion import IngestionService


def test_mock_ingestion_idempotent(client):
    h = register(client)
    w, p = setup_project(client, h)
    r = client.post(
        "/api/v1/projects/" + p["id"] + "/sources",
        headers=h,
        json={"platform": "CUSTOM", "external_id": "demo", "name": "Demo"},
    )
    assert r.status_code == 201
    with client.db_factory() as db:
        service = IngestionService(db)
        ids = asyncio.run(service.sync_source(UUID(r.json()["id"])))
        assert len(ids) == 16
        asyncio.run(service.sync_source(UUID(r.json()["id"])))
        assert db.scalar(select(func.count()).select_from(Comment)) == 16
        assert db.scalar(select(func.count()).select_from(Post)) == 1
