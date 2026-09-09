from app.core.config import settings
from .mock import MockAIProvider
from .llm import LLMProvider


def ai_provider():
    if settings.ai_provider == "mock":
        return MockAIProvider()
    if settings.ai_provider == "llm":
        return LLMProvider(settings.ai_api_key, settings.ai_base_url, settings.ai_model)
    raise ValueError("Unsupported AI provider")
