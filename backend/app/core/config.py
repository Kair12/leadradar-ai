from functools import lru_cache
from pathlib import Path
import secrets
from cryptography.fernet import Fernet
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_env: str = "development"
    database_url: str = "sqlite:///./leadradar.db"
    database_password_file: str = ""
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = ""
    encryption_key: str = ""
    frontend_url: str = "http://localhost:3000"
    ai_provider: str = "mock"
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = ""
    youtube_api_key: str = ""
    ai_batch_size: int = 20
    ai_max_concurrency: int = 3
    lead_threshold: int = 40
    warm_threshold: int = 50
    hot_threshold: int = 80
    task_always_eager: bool = False
    cookie_secure: bool = False
    rate_limit: int = 120
    demo_email: str = "demo@leadradar.ai"
    demo_password: str = ""


@lru_cache
def get_settings():
    s = Settings()
    if s.database_password_file:
        from sqlalchemy.engine import make_url

        s.database_url = (
            make_url(s.database_url)
            .set(password=Path(s.database_password_file).read_text().strip())
            .render_as_string(hide_password=False)
        )
    if s.app_env == "production" and (
        len(s.jwt_secret) < 32 or not s.encryption_key or not s.cookie_secure
    ):
        raise RuntimeError(
            "Production requires JWT_SECRET (32+ chars), ENCRYPTION_KEY and COOKIE_SECURE=true"
        )
    if not s.jwt_secret or not s.encryption_key:
        if s.app_env == "production":
            raise RuntimeError("JWT_SECRET and ENCRYPTION_KEY are required in production")
        # Shared persistent development secrets, never bundled into the image or repository.
        folder = Path("data")
        folder.mkdir(exist_ok=True)
        for field, generate in [
            ("jwt_secret", lambda: secrets.token_urlsafe(48)),
            ("encryption_key", lambda: Fernet.generate_key().decode()),
        ]:
            path = folder / field
            if not getattr(s, field):
                try:
                    with path.open("x") as f:
                        f.write(generate())
                    path.chmod(0o600)
                except FileExistsError:
                    pass
                setattr(s, field, path.read_text().strip())
    return s


settings = get_settings()
