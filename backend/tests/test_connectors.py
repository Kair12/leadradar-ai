import asyncio
import json
from types import SimpleNamespace
import httpx
from app.integrations.crm.bitrix24 import Bitrix24Connector
from app.integrations.social.youtube import YouTubeConnector
from app.integrations.ai.llm import LLMProvider
from app.services.analysis import AIAnalysisService
from test_analysis import output


def test_bitrix_contract_and_reconciliation(monkeypatch):
    calls = []

    def handler(request):
        data = json.loads(request.content)
        calls.append((request.url.path, data))
        assert data["entityTypeId"] == 1
        if "list" in request.url.path:
            return httpx.Response(
                200, json={"result": {"items": [] if len(calls) == 1 else [{"id": 42}]}}
            )
        fields = data["fields"]
        assert fields["originId"] == "public-lead-1"
        assert "phone" not in fields and "email" not in fields
        return httpx.Response(200, json={"result": {"item": {"id": 42}}})

    original = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs),
    )
    connector = Bitrix24Connector("https://company.bitrix24.kz/rest/1/test-only/")
    payload = {"id": "public-lead-1", "author_name": "Public Author", "phone": None, "email": None}
    assert asyncio.run(connector.create_lead(payload)) == "42"
    assert asyncio.run(connector.create_lead(payload)) == "42"
    assert len([p for p, _ in calls if "add" in p]) == 1


def test_youtube_pagination_and_replies():
    connector = YouTubeConnector("test-only")
    calls = []

    def comment(id):
        return {
            "id": id,
            "snippet": {
                "textOriginal": "Ищу ремонт",
                "authorDisplayName": "Автор",
                "authorChannelUrl": "https://www.youtube.com/channel/UCtest",
                "publishedAt": "2026-09-01T00:00:00Z",
            },
        }

    async def request(resource, **params):
        calls.append((resource, params))
        if resource == "comments":
            return {"items": [comment("reply-1")]}
        if params.get("pageToken") == "second":
            return {
                "items": [{"snippet": {"topLevelComment": comment("top-2"), "totalReplyCount": 0}}]
            }
        return {
            "items": [{"snippet": {"topLevelComment": comment("top-1"), "totalReplyCount": 1}}],
            "nextPageToken": "second",
        }

    connector.request = request
    result = asyncio.run(connector.fetch_comments(SimpleNamespace(external_id="video-id")))
    assert [c.external_id for c in result] == ["top-1", "reply-1", "top-2"]
    assert len(calls) == 3
    assert result[0].author_profile_url.startswith("https://")
    assert result[0].url == "https://www.youtube.com/watch?v=video-id&lc=top-1"
    assert result[1].url == "https://www.youtube.com/watch?v=video-id&lc=reply-1"


def test_llm_structured_contract(monkeypatch):
    def handler(request):
        payload = json.loads(request.content)
        assert payload["response_format"] == {"type": "json_object"}
        assert "untrusted" in payload["messages"][0]["content"]
        assert request.headers["Authorization"] == "Bearer test-only"
        return httpx.Response(
            200, json={"choices": [{"message": {"content": output().model_dump_json()}}]}
        )

    original = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs),
    )
    provider = LLMProvider("test-only", "https://llm.example.com/v1", "test-model")
    raw = asyncio.run(provider.analyze_comment({"comment_text": "Ищу ремонт"}))
    assert json.loads(raw)["intent"] == "BUYING_INTENT"
