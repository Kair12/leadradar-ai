from uuid import UUID
from fastapi import APIRouter, Depends, Query
from app.api.deps import current_user
from app.core.database import get_db
from app.services.jobs import JobService

router = APIRouter(tags=["Background jobs"])


def service(db=Depends(get_db), user=Depends(current_user)):
    return JobService(db, user)


@router.post("/sources/{id}/sync", status_code=202)
def sync(id: UUID, s=Depends(service)):
    return s.sync(id)


@router.post("/projects/{id}/analyze", status_code=202)
def analyze(id: UUID, s=Depends(service)):
    return s.analyze(id)


@router.get("/jobs/{id}")
def job(id: UUID, s=Depends(service)):
    return s.job(id)


@router.get("/projects/{id}/comments")
def comments(
    id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    s=Depends(service),
):
    return s.comments(id, page, page_size)
