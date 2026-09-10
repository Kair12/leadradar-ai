from types import SimpleNamespace
import pytest
from pydantic import ValidationError
from app.schemas.core import SourceInput
from app.integrations.social.links import comment_link
from test_foundation import register


@pytest.mark.parametrize(
    "platform,external,url",
    [
        ("TELEGRAM_CHANNEL", "https://t.me/example_news", "https://t.me/example_news"),
        ("TELEGRAM_GROUP", "@example_group", "https://t.me/example_group"),
        (
            "INSTAGRAM",
            "https://www.instagram.com/example.brand/",
            "https://instagram.com/example.brand",
        ),
        ("TIKTOK", "https://www.tiktok.com/@example", "https://tiktok.com/@example"),
    ],
)
def test_new_source_types(client, platform, external, url):
    h = register(client)
    w = client.post("/api/v1/workspaces", headers=h, json={"name": "Sources"}).json()
    p = client.post(
        "/api/v1/projects", headers=h, json={"name": "Project", "workspace_id": w["id"]}
    ).json()
    response = client.post(
        f"/api/v1/projects/{p['id']}/sources",
        headers=h,
        json={"name": "Account", "platform": platform, "external_id": external},
    )
    assert response.status_code == 201, response.text
    s = response.json()
    assert s["url"] == url and s["mode"] == "connection_required"
    assert client.post(f"/api/v1/sources/{s['id']}/sync", headers=h).status_code == 409


@pytest.mark.parametrize(
    "external",
    [
        "https://evil.example/account",
        "https://t.me/example/42",
        "javascript:alert(1)",
        "https://user:pass@t.me/example",
    ],
)
def test_invalid_source_address(external):
    with pytest.raises(ValidationError):
        SourceInput(platform="TELEGRAM_CHANNEL", name="Test", external_id=external)


def test_permalinks_and_legacy_demo():
    c = SimpleNamespace(url="", meta={}, external_id="comment-reply")
    p = SimpleNamespace(meta={}, external_id="video")
    s = SimpleNamespace(platform="YOUTUBE")
    assert comment_link(c, p, s) == "https://www.youtube.com/watch?v=video&lc=comment-reply"
    c.url = "https://t.me/example/42"
    s.platform = "TELEGRAM_GROUP"
    assert comment_link(c, p, s) == c.url
    c.url = "javascript:alert(1)"
    assert comment_link(c, p, s) == ""
    c.meta = {"demo": True}
    s.platform = "YOUTUBE"
    assert comment_link(c, p, s) == ""
