import asyncio
from uuid import UUID
import pytest
from sqlalchemy import select, func
from pydantic import ValidationError
from app.schemas.analysis import AnalysisOutput
from app.services.scoring import lead_score, temperature
from app.services.analysis import AIAnalysisService
from app.integrations.ai.mock import MockAIProvider
from app.services.ingestion import IngestionService
from app.models import Comment, Lead, CommentAnalysis
from test_foundation import register
from test_core import setup_project


def output(**changes):
    data = {
        "language": "ru",
        "is_spam": False,
        "is_relevant": True,
        "is_lead": True,
        "intent": "BUYING_INTENT",
        "intent_confidence": 0.95,
        "urgency": "HIGH",
        "product": "Ремонт",
        "location": "Астана",
        "budget_text": "5 млн",
        "sentiment": "NEUTRAL",
        "reason": "Ищет услугу",
        "signals": {
            "commercial_intent": True,
            "service_match": True,
            "location_match": True,
            "urgency_signal": True,
            "budget_signal": True,
        },
    }
    data.update(changes)
    return AnalysisOutput.model_validate(data)


@pytest.mark.parametrize(
    "score,expected",
    [(0, "COLD"), (49, "COLD"), (50, "WARM"), (79, "WARM"), (80, "HOT"), (100, "HOT")],
)
def test_temperatures(score, expected):
    assert temperature(score) == expected


def test_scoring():
    assert lead_score(output()) == 100
    assert lead_score(output(intent="SERVICE_SEARCH")) == 95
    assert lead_score(output(is_spam=True)) == 0
    assert lead_score(output(is_relevant=False)) == 0
    assert lead_score(output(urgency="MEDIUM")) == 93
    with pytest.raises(ValidationError):
        output(intent_confidence=1.5)
    with pytest.raises(ValidationError):
        output(intent="MADE_UP")
    with pytest.raises(ValidationError):
        output(is_spam="false")


def test_analysis_and_retry(client):
    h = register(client)
    w, p = setup_project(client, h)
    s = client.post(
        "/api/v1/projects/" + p["id"] + "/sources",
        headers=h,
        json={"name": "Demo", "platform": "CUSTOM", "external_id": "demo"},
    ).json()
    with client.db_factory() as db:
        ids = asyncio.run(IngestionService(db).sync_source(UUID(s["id"])))
        service = AIAnalysisService(db)
        for id in ids:
            asyncio.run(service.analyze_comment(id))
        assert db.scalar(select(func.count()).select_from(CommentAnalysis)) == 16
        count = db.scalar(select(func.count()).select_from(Lead))
        assert count > 5
        asyncio.run(service.analyze_comment(ids[0]))
        assert db.scalar(select(func.count()).select_from(Lead)) == count

        class Bad:
            model_name = "bad"
            calls = 0

            async def analyze_comment(self, context):
                self.calls += 1
                return "{invalid"

        bad = Bad()
        with pytest.raises(Exception):
            asyncio.run(AIAnalysisService(db, bad).validated({}))
        assert bad.calls == 2
