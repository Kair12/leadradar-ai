"""Idempotent demo data: python -m app.seed. Never run automatically in production."""

import asyncio
import secrets
from datetime import timedelta
from pathlib import Path
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password, encrypt
from app.models import (
    User,
    Workspace,
    WorkspaceMember,
    Project,
    ProjectService,
    Source,
    Integration,
    Lead,
    now,
)
from app.repositories.base import Repository
from app.services.ingestion import IngestionService
from app.services.analysis import AIAnalysisService
from app.integrations.ai.mock import MockAIProvider


async def seed():
    if settings.app_env == "production":
        raise RuntimeError("Demo seed is disabled in production")
    with SessionLocal() as db:
        repo = Repository(db)
        user = repo.one(User, User.email == settings.demo_email)
        if user:
            print("Demo already exists: " + settings.demo_email)
            return
        password = settings.demo_password or secrets.token_urlsafe(16)
        user = repo.add(
            User,
            email=settings.demo_email,
            full_name="Александр",
            password_hash=hash_password(password),
        )
        workspace = repo.add(Workspace, name="Студия Пространство", owner_id=user.id)
        repo.add(WorkspaceMember, workspace_id=workspace.id, user_id=user.id, role="OWNER")
        project = repo.add(
            Project,
            workspace_id=workspace.id,
            name="Ремонт квартир — Астана",
            industry="Строительство и ремонт",
            description="Ремонт квартир под ключ и дизайн интерьера в Астане.",
            location="Астана",
            target_audience="Владельцы квартир в новостройках, которые ищут надёжную бригаду для ремонта.",
        )
        for name, keywords in [
            ("Ремонт квартир", ["ремонт", "бригада", "ремонт под ключ"]),
            ("Дизайн интерьера", ["дизайн", "интерьер"]),
        ]:
            repo.add(ProjectService, project_id=project.id, name=name, keywords=keywords)
        source = repo.add(
            Source,
            project_id=project.id,
            name="Ремонт и интерьер · Демо",
            platform="CUSTOM",
            external_id="demo-renovation",
        )
        repo.add(
            Integration,
            workspace_id=workspace.id,
            type="CRM",
            provider="mock",
            credentials_encrypted=encrypt({}),
        )
        db.commit()
        ids = await IngestionService(db).sync_source(source.id)
        for i, id in enumerate(ids):
            lead = await AIAnalysisService(db, MockAIProvider()).analyze_comment(id)
            if lead:
                # Historical timestamps only for explicitly seeded demonstration records.
                lead.created_at = now() - timedelta(days=max(0, 7 - i // 2), hours=i)
                if i in (2, 7):
                    lead.status = "REVIEWED"
                db.commit()
        print("Demo email: " + settings.demo_email)
        print("Demo password (save it): " + password)


if __name__ == "__main__":
    asyncio.run(seed())
