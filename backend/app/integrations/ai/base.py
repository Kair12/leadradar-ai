from abc import ABC, abstractmethod


class AIProvider(ABC):
    model_name: str

    @abstractmethod
    async def analyze_comment(self, context: dict) -> dict | str: ...
