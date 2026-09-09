from uuid import UUID
from fastapi import APIRouter, Depends, Query
from app.core.database import get_db
from app.api.deps import current_user
from app.services.dashboard import DashboardService

router = APIRouter(tags=["Analytics"])


@router.get("/dashboard")
def dashboard(
    workspace_id: UUID | None = None,
    days: int = Query(14, ge=7, le=90),
    db=Depends(get_db),
    user=Depends(current_user),
):
    return DashboardService(db, user).overview(workspace_id, days)
