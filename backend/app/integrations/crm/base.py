from abc import ABC, abstractmethod


class CRMConnector(ABC):
    @abstractmethod
    async def validate_credentials(self): ...
    @abstractmethod
    async def create_lead(self, lead: dict) -> str: ...
    @abstractmethod
    async def update_lead(self, id: str, lead: dict): ...
