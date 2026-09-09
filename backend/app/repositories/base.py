from sqlalchemy import select
from app.models import WorkspaceMember


class Repository:
    def __init__(self, db):
        self.db = db

    def get(self, model, id):
        return self.db.get(model, id)

    def list(self, model, *conditions):
        return list(self.db.scalars(select(model).where(*conditions)))

    def one(self, model, *conditions):
        return self.db.scalar(select(model).where(*conditions))

    def add(self, model, **values):
        obj = model(**values)
        self.db.add(obj)
        self.db.flush()
        return obj

    def workspaces(self, user_id):
        return select(WorkspaceMember.workspace_id).where(WorkspaceMember.user_id == user_id)
