from .base import CRMConnector


class MockCRMConnector(CRMConnector):
    async def validate_credentials(self):
        return True

    async def create_lead(self, lead):
        return "mock-" + lead["id"]

    async def update_lead(self, id, lead):
        return id
