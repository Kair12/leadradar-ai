from sqlalchemy.exc import IntegrityError
from app.models import Source, Project, Post, Comment, now
from app.repositories.base import Repository
from app.integrations.social.factory import social_connector


class IngestionService:
    def __init__(self, db):
        self.db, self.repo = db, Repository(db)

    def upsert(self, model, conditions, values):
        obj = self.repo.one(model, *conditions)
        if obj:
            return obj
        try:
            with self.db.begin_nested():
                return self.repo.add(model, **values)
        except IntegrityError:
            return self.repo.one(model, *conditions)

    async def sync_post_comments(self, post, connector):
        ids = []
        for item in await connector.fetch_comments(post):
            if not item.meta.get("demo") and not item.url.startswith("https://"):
                raise ValueError("Connector must provide the original comment/message HTTPS permalink")
            values = item.model_dump()
            values["text"] = values["text"].strip()[:20000]
            if not values["text"]:
                continue
            comment = self.upsert(
                Comment,
                [Comment.post_id == post.id, Comment.external_id == item.external_id],
                {"post_id": post.id, **values},
            )
            if item.url:
                comment.url = item.url
            if comment.processing_status in ("NEW", "FAILED", "QUEUED"):
                comment.processing_status = "QUEUED"
                ids.append(comment.id)
        self.db.commit()
        return ids

    async def sync_source(self, source_id):
        source = self.repo.get(Source, source_id)
        if not source:
            return []
        project = self.repo.get(Project, source.project_id)
        if source.status == "PAUSED" or project.status != "ACTIVE":
            return []
        connector = social_connector(source)
        if not await connector.validate_source(source):
            raise ValueError("Invalid source identifier")
        ids = []
        for item in await connector.fetch_posts(source):
            post = self.upsert(
                Post,
                [Post.source_id == source.id, Post.external_id == item.external_id],
                {"source_id": source.id, **item.model_dump()},
            )
            self.db.commit()
            ids.extend(await self.sync_post_comments(post, connector))
        source.last_synced_at = now()
        source.status = "ACTIVE"
        self.db.commit()
        return ids
