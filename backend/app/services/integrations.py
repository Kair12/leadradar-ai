from urllib.parse import urlparse
import os
from app.core.errors import AppError
from app.core.security import encrypt
from app.models import Integration
from app.services.core import CoreService, serialize
from app.integrations.crm.bitrix24 import Bitrix24Connector


def validate_webhook(url):
    parsed = urlparse(url)
    allowed = {
        h.strip().lower() for h in os.getenv("WEBHOOK_ALLOWED_HOSTS", "").split(",") if h.strip()
    }
    if (
        parsed.scheme != "https"
        or parsed.hostname not in allowed
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
    ):
        raise ValueError("Webhook должен использовать HTTPS и хост из WEBHOOK_ALLOWED_HOSTS")
    return url


class IntegrationService(CoreService):
    def list(self, workspace_id):
        self.workspace(workspace_id)
        return [
            serialize(i, exclude={"credentials_encrypted"})
            for i in self.repo.list(Integration, Integration.workspace_id == workspace_id)
        ]

    async def create(self, data):
        self.workspace(data.workspace_id, True)
        try:
            if data.provider == "bitrix24":
                connector = Bitrix24Connector(data.credentials.get("webhook_url", ""))
                await connector.validate_credentials()
            elif data.provider == "webhook":
                validate_webhook(data.credentials.get("url", ""))
        except Exception:
            raise AppError(
                "INTEGRATION_INVALID",
                "Не удалось проверить интеграцию. Проверьте URL, права CRM и разрешённые хосты.",
                422,
            )
        obj = self.repo.one(
            Integration,
            Integration.workspace_id == data.workspace_id,
            Integration.type == data.type,
            Integration.provider == data.provider,
        )
        if obj:
            obj.credentials_encrypted = encrypt(data.credentials)
            obj.is_active = True
        else:
            obj = self.repo.add(
                Integration,
                workspace_id=data.workspace_id,
                type=data.type,
                provider=data.provider,
                credentials_encrypted=encrypt(data.credentials),
            )
        self.db.commit()
        return serialize(obj, exclude={"credentials_encrypted"})

    def remove(self, id):
        obj = self.repo.get(Integration, id)
        if not obj:
            raise AppError("INTEGRATION_NOT_FOUND", "Интеграция не найдена", 404)
        self.workspace(obj.workspace_id, True)
        return self.delete(obj)
