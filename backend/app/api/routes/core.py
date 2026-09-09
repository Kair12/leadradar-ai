from uuid import UUID
from fastapi import APIRouter, Depends
from app.api.deps import current_user
from app.core.database import get_db
from app.services.core import CoreService, serialize
from app.schemas.core import (
    WorkspaceInput,
    MemberInput,
    ProjectInput,
    ProjectPatch,
    SourceInput,
    SourcePatch,
)

router = APIRouter(tags=["Workspaces, projects and sources"])


def service(db=Depends(get_db), user=Depends(current_user)):
    return CoreService(db, user)


@router.get("/workspaces")
def workspaces(s=Depends(service)):
    return s.list_workspaces()


@router.post("/workspaces", status_code=201)
def create_workspace(data: WorkspaceInput, s=Depends(service)):
    return s.create_workspace(data)


@router.get("/workspaces/{id}")
def workspace(id: UUID, s=Depends(service)):
    return serialize(s.workspace(id))


@router.patch("/workspaces/{id}")
def update_workspace(id: UUID, data: WorkspaceInput, s=Depends(service)):
    return s.update_workspace(id, data)


@router.delete("/workspaces/{id}")
def delete_workspace(id: UUID, s=Depends(service)):
    return s.delete(s.workspace(id, True))


@router.get("/workspaces/{id}/members")
def members(id: UUID, s=Depends(service)):
    return s.members(id)


@router.post("/workspaces/{id}/members", status_code=201)
def add_member(id: UUID, data: MemberInput, s=Depends(service)):
    return s.add_member(id, data)


@router.get("/projects")
def projects(workspace_id: UUID | None = None, s=Depends(service)):
    return s.list_projects(workspace_id)


@router.post("/projects", status_code=201)
def create_project(data: ProjectInput, s=Depends(service)):
    return s.create_project(data)


@router.get("/projects/{id}")
def project(id: UUID, s=Depends(service)):
    return s.project_data(s.project(id))


@router.patch("/projects/{id}")
def update_project(id: UUID, data: ProjectPatch, s=Depends(service)):
    return s.update_project(id, data)


@router.delete("/projects/{id}")
def delete_project(id: UUID, s=Depends(service)):
    return s.delete(s.project(id, True))


@router.get("/sources")
def sources(workspace_id: UUID | None = None, s=Depends(service)):
    return s.list_sources(workspace_id=workspace_id)


@router.get("/projects/{id}/sources")
def project_sources(id: UUID, s=Depends(service)):
    return s.list_sources(project_id=id)


@router.post("/projects/{id}/sources", status_code=201)
def create_source(id: UUID, data: SourceInput, s=Depends(service)):
    return s.create_source(id, data)


@router.patch("/sources/{id}")
def update_source(id: UUID, data: SourcePatch, s=Depends(service)):
    return s.update_source(id, data)


@router.delete("/sources/{id}")
def delete_source(id: UUID, s=Depends(service)):
    return s.delete(s.source(id, True))
