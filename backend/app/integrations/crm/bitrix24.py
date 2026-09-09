import json
from urllib.parse import urlparse
import httpx
from .base import CRMConnector


def validate_bitrix_url(url):
    parsed = urlparse(url)
    host = parsed.hostname or ""
    domains = (
        "bitrix24.ru",
        "bitrix24.kz",
        "bitrix24.com",
        "bitrix24.eu",
        "bitrix24.de",
        "bitrix24.by",
        "bitrix24.ua",
    )
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
        or not any(host.endswith("." + d) for d in domains)
        or not parsed.path.startswith("/rest/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "Используйте HTTPS webhook облачного Bitrix24 вида https://company.bitrix24.kz/rest/user/key/"
        )
    return url.rstrip("/") + "/"


class Bitrix24Connector(CRMConnector):
    def __init__(self, webhook_url):
        self.url = validate_bitrix_url(webhook_url)

    async def call(self, method, payload):
        async with httpx.AsyncClient(timeout=30, follow_redirects=False) as client:
            response = await client.post(self.url + method + ".json", json=payload)
            response.raise_for_status()
            data = response.json()
            if data.get("error"):
                raise ValueError("Bitrix24 rejected the request")
            return data["result"]

    async def validate_credentials(self):
        await self.call("crm.item.fields", {"entityTypeId": 1})
        return True

    def fields(self, lead):
        return {
            "title": "LeadRadar · " + lead["author_name"],
            "name": lead["author_name"],
            "sourceId": "WEB",
            "originatorId": "leadradar",
            "originId": lead["id"],
            "comments": json.dumps(lead, ensure_ascii=False, indent=2),
        }

    async def create_lead(self, lead):
        # Reconcile after uncertain network responses before attempting another create.
        found = await self.call(
            "crm.item.list",
            {
                "entityTypeId": 1,
                "filter": {"=originatorId": "leadradar", "=originId": lead["id"]},
                "select": ["id"],
            },
        )
        if found.get("items"):
            return str(found["items"][0]["id"])
        result = await self.call("crm.item.add", {"entityTypeId": 1, "fields": self.fields(lead)})
        return str(result["item"]["id"])

    async def update_lead(self, id, lead):
        await self.call(
            "crm.item.update", {"entityTypeId": 1, "id": id, "fields": self.fields(lead)}
        )
        return id
