from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import select
from app.core.config import settings
from app.core.errors import AppError
from app.models import Job, Project, Comment, Post, Source
from app.services.core import CoreService, serialize

executor = ThreadPoolExecutor(max_workers=2)


def dispatch(job_id):
    from app.tasks.pipeline import run_job

    if settings.task_always_eager and settings.app_env != "production":
        executor.submit(run_job, str(job_id))
    else:
        run_job.apply_async(args=[str(job_id)], task_id=str(job_id), retry=False)


class JobService(CoreService):
    def enqueue(self, kind, target_id, workspace_id):
        existing = self.repo.one(
            Job,
            Job.kind == kind,
            Job.target_id == target_id,
            Job.status.in_(["QUEUED", "PROCESSING"]),
        )
        if existing:
            return {"status": "queued", "job_id": existing.id}
        job = self.repo.add(Job, workspace_id=workspace_id, kind=kind, target_id=target_id)
        self.db.commit()
        try:
            dispatch(job.id)
        except Exception:
            job.status = "FAILED"
            job.error = "Очередь недоступна. Повторите запуск."
            self.db.commit()
            raise AppError("QUEUE_UNAVAILABLE", job.error, 503)
        return {"status": "queued", "job_id": job.id}

    def sync(self, id):
        source = self.source(id, True)
        if source.platform not in ("CUSTOM", "YOUTUBE"):
            raise AppError(
                "CONNECTOR_REQUIRED",
                "Источник сохранён. Для сбора данных требуется подключить интеграцию этой платформы.",
                409,
            )
        project = self.project(source.project_id, True)
        if source.status == "PAUSED" or project.status != "ACTIVE":
            raise AppError("PAUSED", "Возобновите проект и источник перед синхронизацией", 409)
        return self.enqueue("sync_source", source.id, project.workspace_id)

    def analyze(self, id):
        project = self.project(id, True)
        return self.enqueue("analyze_project", id, project.workspace_id)

    def job(self, id):
        job = self.repo.get(Job, id)
        if not job:
            raise AppError("JOB_NOT_FOUND", "Задание не найдено", 404)
        self.workspace(job.workspace_id)
        return serialize(job)

    def comments(self, project_id, page, page_size):
        from sqlalchemy import func
        from app.models import CommentAnalysis

        self.project(project_id)
        query = (
            select(Comment)
            .join(Post, Comment.post_id == Post.id)
            .join(Source, Post.source_id == Source.id)
            .where(Source.project_id == project_id)
        )
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        items = []
        for c in self.db.scalars(
            query.order_by(Comment.published_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ):
            a = self.repo.one(CommentAnalysis, CommentAnalysis.comment_id == c.id)
            items.append({**serialize(c), "analysis": serialize(a) if a else None})
        return {"items": items, "total": total, "page": page, "page_size": page_size}
