import asyncio
import json
import logging
from uuid import UUID
from datetime import timedelta
from sqlalchemy import select, update, or_
from app.core.database import SessionLocal
from app.models import Job, Source, Post, Comment, Lead, AutomationExecution, now
from app.services.ingestion import IngestionService
from app.services.analysis import AIAnalysisService, analyze_comment_batch as batch
from app.workers.celery_app import celery

logger = logging.getLogger("leadradar")


def recover_automation_leads(db, job, current_ids):
    """Recover the persisted handoff if a worker died after analysis committed."""
    scope = (
        select(Lead.id)
        .join(Comment, Lead.comment_id == Comment.id)
        .join(Post, Comment.post_id == Post.id)
        .join(Source, Post.source_id == Source.id)
    )
    scope = (
        scope.where(Source.id == job.target_id)
        if job.kind == "sync_source"
        else scope.where(Source.project_id == job.target_id)
    )
    failed = select(AutomationExecution.lead_id).where(AutomationExecution.status != "COMPLETED")
    scope = scope.where(or_(Lead.created_at >= job.created_at, Lead.id.in_(failed)))
    return list(set(current_ids) | set(db.scalars(scope)))


@celery.task(bind=True, max_retries=3, name="run_job")
def run_job(self, job_id):
    with SessionLocal() as db:
        job = db.get(Job, UUID(job_id))
        if not job or job.status == "COMPLETED":
            return
        claimed = db.execute(
            update(Job)
            .where(
                Job.id == job.id,
                or_(
                    Job.status.in_(["QUEUED", "FAILED"]),
                    Job.updated_at < now() - timedelta(minutes=15),
                ),
            )
            .values(status="PROCESSING", error=None)
        )
        db.commit()
        if not claimed.rowcount:
            return
        try:
            if job.kind == "sync_source":
                ids = asyncio.run(IngestionService(db).sync_source(job.target_id))
                leads = asyncio.run(batch(ids, SessionLocal))
                for lead_id in recover_automation_leads(db, job, leads):
                    execute_automation(str(lead_id))
            elif job.kind == "analyze_project":
                ids = list(
                    db.scalars(
                        select(Comment.id)
                        .join(Post, Comment.post_id == Post.id)
                        .join(Source, Post.source_id == Source.id)
                        .where(
                            Source.project_id == job.target_id,
                            Comment.processing_status != "PROCESSED",
                        )
                    )
                )
                leads = asyncio.run(batch(ids, SessionLocal))
                for lead_id in recover_automation_leads(db, job, leads):
                    execute_automation(str(lead_id))
            elif job.kind == "sync_lead_to_crm":
                sync_lead_to_crm(str(job.target_id))
            else:
                raise ValueError("Unsupported job")
            job.status = "COMPLETED"
            db.commit()
            logger.info(
                json.dumps(
                    {
                        "event": "job_completed",
                        "job_id": job_id,
                        "workspace_id": str(job.workspace_id),
                    }
                )
            )
        except Exception as exc:
            db.rollback()
            job = db.get(Job, UUID(job_id))
            if job:
                job.status = "FAILED"
                job.error = "Не удалось выполнить задание. Проверьте настройки интеграции и повторите запуск."
                if job.kind == "sync_source":
                    source = db.get(Source, job.target_id)
                    if source:
                        source.status = "ERROR"
                db.commit()
            logger.error(
                json.dumps(
                    {"event": "job_failed", "job_id": job_id, "error_type": type(exc).__name__}
                )
            )
            if self.request.id and self.request.retries < self.max_retries:
                raise self.retry(countdown=2 ** (self.request.retries + 1))


@celery.task(name="sync_source")
def sync_source(source_id):
    with SessionLocal() as db:
        ids = asyncio.run(IngestionService(db).sync_source(UUID(source_id)))
    return analyze_comment_batch([str(x) for x in ids])


@celery.task(name="sync_post_comments")
def sync_post_comments(post_id):
    from app.integrations.social.factory import social_connector

    with SessionLocal() as db:
        post = db.get(Post, UUID(post_id))
        if not post:
            return
        source = db.get(Source, post.source_id)
        ids = asyncio.run(IngestionService(db).sync_post_comments(post, social_connector(source)))
    return analyze_comment_batch([str(x) for x in ids])


@celery.task(name="analyze_comment")
def analyze_comment(comment_id):
    return analyze_comment_batch([comment_id])


@celery.task(name="analyze_comment_batch")
def analyze_comment_batch(ids):
    leads = asyncio.run(batch([UUID(x) for x in ids], SessionLocal))
    for id in leads:
        execute_automation(str(id))
    return [str(id) for id in leads]


@celery.task(
    name="execute_automation", autoretry_for=(ConnectionError,), retry_backoff=True, max_retries=3
)
def execute_automation(lead_id):
    from app.services.automation import AutomationService

    with SessionLocal() as db:
        asyncio.run(AutomationService(db).execute(UUID(lead_id)))


@celery.task(name="sync_lead_to_crm")
def sync_lead_to_crm(lead_id):
    from app.services.crm import CRMService

    with SessionLocal() as db:
        return asyncio.run(CRMService(db).sync(UUID(lead_id)))
