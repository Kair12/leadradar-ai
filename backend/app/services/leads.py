from app.integrations.social.links import comment_link
from sqlalchemy import select, func, or_
from app.models import Lead, Comment, CommentAnalysis, Post, Source, Project, WorkspaceMember
from app.services.core import CoreService, serialize
from app.core.errors import AppError


class LeadService(CoreService):
    def lead(self, id):
        lead = self.repo.get(Lead, id)
        if not lead:
            raise AppError("LEAD_NOT_FOUND", "Лид не найден", 404)
        self.project(lead.project_id)
        return lead

    def data(self, lead):
        c = self.repo.get(Comment, lead.comment_id)
        post = self.repo.get(Post, c.post_id)
        source = self.repo.get(Source, post.source_id)
        a = self.repo.one(CommentAnalysis, CommentAnalysis.comment_id == c.id)
        project = self.repo.get(Project, lead.project_id)
        return {
            **serialize(lead),
            "comment": {**serialize(c), "url": comment_link(c, post, source)},
            "post": serialize(post),
            "source": serialize(source),
            "analysis": serialize(a, exclude={"raw_ai_response"}) if a else None,
            "project_name": project.name,
        }

    def list(self, f):
        query = (
            select(Lead)
            .join(Project, Lead.project_id == Project.id)
            .join(Comment, Lead.comment_id == Comment.id)
            .join(CommentAnalysis, CommentAnalysis.comment_id == Comment.id)
            .join(Post, Comment.post_id == Post.id)
            .join(Source, Post.source_id == Source.id)
            .where(Project.workspace_id.in_(self.repo.workspaces(self.user.id)))
        )
        if f.workspace_id:
            self.workspace(f.workspace_id)
            query = query.where(Project.workspace_id == f.workspace_id)
        if f.project_id:
            self.project(f.project_id)
            query = query.where(Lead.project_id == f.project_id)
        for value, column in [
            (f.status, Lead.status),
            (f.temperature, Lead.temperature),
            (f.platform, Source.platform),
            (f.intent, CommentAnalysis.intent),
        ]:
            if value:
                query = query.where(column == value)
        query = query.where(Lead.lead_score >= f.min_score, Lead.lead_score <= f.max_score)
        if f.location:
            query = query.where(CommentAnalysis.location.ilike("%" + f.location + "%"))
        if f.search:
            query = query.where(
                or_(
                    Comment.text.ilike("%" + f.search + "%"),
                    Comment.author_name.ilike("%" + f.search + "%"),
                    Comment.author_username.ilike("%" + f.search + "%"),
                )
            )
        if f.date_from:
            query = query.where(Lead.created_at >= f.date_from)
        if f.date_to:
            query = query.where(Lead.created_at <= f.date_to)
        total = self.db.scalar(select(func.count()).select_from(query.subquery()))
        rows = self.db.scalars(
            query.order_by(Lead.created_at.desc(), Lead.id)
            .offset((f.page - 1) * f.page_size)
            .limit(f.page_size)
        )
        return {
            "items": [self.data(l) for l in rows],
            "total": total,
            "page": f.page,
            "page_size": f.page_size,
        }

    def patch(self, id, data):
        lead = self.lead(id)
        values = data.model_dump(exclude_unset=True)
        if values.get("assigned_to"):
            p = self.project(lead.project_id)
            member = self.repo.one(
                WorkspaceMember,
                WorkspaceMember.workspace_id == p.workspace_id,
                WorkspaceMember.user_id == values["assigned_to"],
            )
            if not member:
                raise AppError(
                    "INVALID_ASSIGNEE", "Ответственный должен быть участником Workspace", 422
                )
        for key, value in values.items():
            if value is not None or key == "assigned_to":
                setattr(lead, key, value)
        self.db.commit()
        return self.data(lead)

    def send_to_crm(self, id):
        from app.services.jobs import JobService

        lead = self.lead(id)
        project = self.project(lead.project_id)
        return JobService(self.db, self.user).enqueue("sync_lead_to_crm", id, project.workspace_id)
