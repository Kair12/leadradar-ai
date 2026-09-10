from sqlalchemy import select, func
from app.models import Workspace, WorkspaceMember, Project, ProjectService, Source, Post, Comment
from app.repositories.base import Repository
from app.core.errors import AppError
from app.core.config import settings


def serialize(obj, exclude=()):
    return {
        prop.key: getattr(obj, prop.key)
        for prop in obj.__mapper__.column_attrs
        if prop.key not in exclude
    }


class CoreService:
    def __init__(self, db, user):
        self.db, self.user, self.repo = db, user, Repository(db)

    def workspace(self, id, owner=False):
        item = self.repo.get(Workspace, id)
        member = self.repo.one(
            WorkspaceMember,
            WorkspaceMember.workspace_id == id,
            WorkspaceMember.user_id == self.user.id,
        )
        if not item or not member:
            raise AppError("WORKSPACE_NOT_FOUND", "Рабочее пространство не найдено", 404)
        if owner and member.role != "OWNER":
            raise AppError("FORBIDDEN", "Нужна роль владельца", 403)
        return item

    def project(self, id, owner=False):
        obj = self.repo.get(Project, id)
        if not obj:
            raise AppError("PROJECT_NOT_FOUND", "Проект не найден", 404)
        self.workspace(obj.workspace_id, owner)
        return obj

    def source(self, id, owner=False):
        obj = self.repo.get(Source, id)
        if not obj:
            raise AppError("SOURCE_NOT_FOUND", "Источник не найден", 404)
        self.project(obj.project_id, owner)
        return obj

    def list_workspaces(self):
        result = []
        for w in sorted(
            self.repo.list(Workspace, Workspace.id.in_(self.repo.workspaces(self.user.id))),
            key=lambda item: item.created_at,
        ):
            role = self.repo.one(
                WorkspaceMember,
                WorkspaceMember.workspace_id == w.id,
                WorkspaceMember.user_id == self.user.id,
            ).role
            result.append({**serialize(w), "role": role})
        return result

    def create_workspace(self, data):
        w = self.repo.add(Workspace, owner_id=self.user.id, **data.model_dump())
        self.repo.add(WorkspaceMember, workspace_id=w.id, user_id=self.user.id, role="OWNER")
        self.db.commit()
        return {**serialize(w), "role": "OWNER"}

    def update_workspace(self, id, data):
        w = self.workspace(id, True)
        w.name = data.name
        self.db.commit()
        return serialize(w)

    def add_member(self, id, data):
        from app.models import User

        self.workspace(id, True)
        user = self.repo.one(User, User.email == str(data.email).lower())
        if not user:
            raise AppError("USER_NOT_FOUND", "Пользователь должен сначала зарегистрироваться", 404)
        member = self.repo.add(WorkspaceMember, workspace_id=id, user_id=user.id, role="MEMBER")
        self.db.commit()
        return serialize(member)

    def members(self, id):
        from app.models import User

        self.workspace(id)
        rows = self.db.execute(
            select(WorkspaceMember, User)
            .join(User, User.id == WorkspaceMember.user_id)
            .where(WorkspaceMember.workspace_id == id)
        ).all()
        return [{**serialize(m), "email": u.email, "full_name": u.full_name} for m, u in rows]

    def delete(self, obj):
        self.db.delete(obj)
        self.db.commit()
        return {"status": "deleted"}

    def project_data(self, p):
        return {
            **serialize(p),
            "services": [
                serialize(s)
                for s in self.repo.list(ProjectService, ProjectService.project_id == p.id)
            ],
            "sources_count": self.db.scalar(
                select(func.count()).select_from(Source).where(Source.project_id == p.id)
            ),
        }

    def list_projects(self, workspace_id=None):
        filters = [Project.workspace_id.in_(self.repo.workspaces(self.user.id))]
        if workspace_id:
            self.workspace(workspace_id)
            filters.append(Project.workspace_id == workspace_id)
        return [self.project_data(p) for p in self.repo.list(Project, *filters)]

    def create_project(self, data):
        self.workspace(data.workspace_id, True)
        p = self.repo.add(Project, **data.model_dump(exclude={"services"}))
        for service in data.services:
            self.repo.add(ProjectService, project_id=p.id, **service.model_dump())
        self.db.commit()
        return self.project_data(p)

    def update_project(self, id, data):
        p = self.project(id, True)
        for key, value in data.model_dump(
            exclude_unset=True, exclude_none=True, exclude={"services"}
        ).items():
            setattr(p, key, value)
        if data.services is not None:
            for service in self.repo.list(ProjectService, ProjectService.project_id == id):
                self.db.delete(service)
            for service in data.services:
                self.repo.add(ProjectService, project_id=id, **service.model_dump())
        self.db.commit()
        return self.project_data(p)

    def source_data(self, s):
        posts = select(Post.id).where(Post.source_id == s.id)
        return {
            **serialize(s),
            "posts_count": self.db.scalar(
                select(func.count()).select_from(Post).where(Post.source_id == s.id)
            ),
            "comments_count": self.db.scalar(
                select(func.count()).select_from(Comment).where(Comment.post_id.in_(posts))
            ),
            "mode": (
                "connection_required"
                if s.platform not in ("CUSTOM", "YOUTUBE")
                else "live"
                if s.platform == "YOUTUBE" and settings.youtube_api_key
                else "mock"
            ),
        }

    def list_sources(self, project_id=None, workspace_id=None):
        if project_id:
            self.project(project_id)
        if workspace_id:
            self.workspace(workspace_id)
        projects = select(Project.id).where(
            Project.workspace_id.in_(self.repo.workspaces(self.user.id))
        )
        if workspace_id:
            projects = projects.where(Project.workspace_id == workspace_id)
        conditions = [Source.project_id.in_(projects)]
        if project_id:
            conditions.append(Source.project_id == project_id)
        return [self.source_data(s) for s in self.repo.list(Source, *conditions)]

    def create_source(self, project_id, data):
        self.project(project_id, True)
        source = self.repo.add(Source, project_id=project_id, **data.model_dump())
        self.db.commit()
        return self.source_data(source)

    def update_source(self, id, data):
        source = self.source(id, True)
        source.status = data.status
        self.db.commit()
        return self.source_data(source)
