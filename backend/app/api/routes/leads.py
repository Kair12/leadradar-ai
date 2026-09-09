from uuid import UUID
from typing import Annotated
from fastapi import APIRouter, Depends, Query
from app.core.database import get_db
from app.api.deps import current_user
from app.schemas.leads import LeadFilters, LeadPatch
from app.services.leads import LeadService

router = APIRouter(prefix="/leads", tags=["Leads"])


def service(db=Depends(get_db), user=Depends(current_user)):
    return LeadService(db, user)


@router.get("")
def leads(filters: Annotated[LeadFilters, Query()], s=Depends(service)):
    return s.list(filters)


@router.get("/{id}")
def lead(id: UUID, s=Depends(service)):
    return s.data(s.lead(id))


@router.patch("/{id}")
def patch(id: UUID, data: LeadPatch, s=Depends(service)):
    return s.patch(id, data)


@router.post("/{id}/send-to-crm", status_code=202)
def send_to_crm(id: UUID, s=Depends(service)):
    return s.send_to_crm(id)
