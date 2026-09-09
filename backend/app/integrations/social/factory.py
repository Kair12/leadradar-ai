from app.core.config import settings
from .mock import MockSocialConnector
from .youtube import YouTubeConnector


def social_connector(source):
    if source.platform == "YOUTUBE" and settings.youtube_api_key:
        return YouTubeConnector(settings.youtube_api_key)
    if source.platform in ("CUSTOM", "YOUTUBE"):
        return MockSocialConnector()
    raise ValueError("Unsupported social provider")
