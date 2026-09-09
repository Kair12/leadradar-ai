import asyncio
import json
import logging
from datetime import timedelta
from sqlalchemy import update, or_
from app.models import Comment, CommentAnalysis, Post, Source, Project, ProjectService, Lead, now
from app.repositories.base import Repository
from app.schemas.analysis import AnalysisOutput
from app.integrations.ai.factory import ai_provider
from app.core.config import settings
from app.services.scoring import lead_score, temperature

logger = logging.getLogger("leadradar")


class AIAnalysisService:
    def __init__(self, db, provider=None):
        self.db, self.repo, self.provider = db, Repository(db), provider or ai_provider()

    async def validated(self, context):
        for attempt in range(2):
            try:
                raw = await self.provider.analyze_comment(context)
                if isinstance(raw, str):
                    raw = raw.strip()
                    if raw.startswith("```"):
                        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
                    raw = json.loads(raw)
                return AnalysisOutput.model_validate(raw)
            except Exception:
                if attempt:
                    raise
                await asyncio.sleep(0.25 * 2**attempt)

    async def analyze_comment(self, id):
        comment = self.repo.get(Comment, id)
        if not comment:
            return None
        existing = self.repo.one(CommentAnalysis, CommentAnalysis.comment_id == id)
        if existing:
            comment.processing_status = "PROCESSED"
            self.db.commit()
            return self.repo.one(Lead, Lead.comment_id == id)
        claimed = self.db.execute(
            update(Comment)
            .where(
                Comment.id == id,
                or_(
                    Comment.processing_status.in_(["NEW", "QUEUED", "FAILED"]),
                    (Comment.processing_status == "PROCESSING")
                    & (Comment.updated_at < now() - timedelta(minutes=10)),
                ),
            )
            .values(processing_status="PROCESSING")
        )
        self.db.commit()
        if not claimed.rowcount:
            return None
        try:
            post = self.repo.get(Post, comment.post_id)
            source = self.repo.get(Source, post.source_id)
            project = self.repo.get(Project, source.project_id)
            services = self.repo.list(ProjectService, ProjectService.project_id == project.id)
            context = {
                "industry": project.industry,
                "project_description": project.description,
                "target_audience": project.target_audience,
                "location": project.location,
                "services": [{"name": s.name, "keywords": s.keywords} for s in services],
                "post_content": post.title + "\n" + post.content,
                "comment_text": comment.text,
            }
            result = await self.validated(context)
            score = lead_score(result)
            self.repo.add(
                CommentAnalysis,
                comment_id=id,
                **result.model_dump(exclude={"signals"}),
                lead_score=score,
                raw_ai_response=result.model_dump(),
                model_name=self.provider.model_name,
            )
            lead = None
            if (
                result.is_lead
                and result.signals.commercial_intent
                and score >= settings.lead_threshold
                and not result.is_spam
                and result.is_relevant
            ):
                lead = self.repo.add(
                    Lead,
                    project_id=project.id,
                    comment_id=id,
                    lead_score=score,
                    temperature=temperature(score),
                )
            comment.processing_status = "PROCESSED"
            self.db.commit()
            logger.info(
                json.dumps(
                    {
                        "event": "comment_processed",
                        "workspace_id": str(project.workspace_id),
                        "project_id": str(project.id),
                        "comment_id": str(id),
                        "score": score,
                    }
                )
            )
            return lead
        except Exception as exc:
            self.db.rollback()
            comment = self.repo.get(Comment, id)
            if comment:
                comment.processing_status = "FAILED"
                self.db.commit()
            logger.error(
                json.dumps(
                    {
                        "event": "comment_failed",
                        "comment_id": str(id),
                        "error_type": type(exc).__name__,
                    }
                )
            )
            return None


async def analyze_comment_batch(ids, session_factory, provider=None):
    semaphore = asyncio.Semaphore(max(1, settings.ai_max_concurrency))

    async def one(id):
        async with semaphore:
            with session_factory() as db:
                lead = await AIAnalysisService(db, provider).analyze_comment(id)
                return lead.id if lead else None

    leads = []
    size = max(1, settings.ai_batch_size)
    for start in range(0, len(ids), size):
        leads.extend(await asyncio.gather(*(one(id) for id in ids[start : start + size])))
    return [id for id in leads if id]
