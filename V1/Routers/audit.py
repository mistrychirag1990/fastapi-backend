from fastapi import APIRouter, Depends, Request,Query
from typing import List, Optional
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from V1.utils.decorators import api_error_handler, access_control
from V1.modules.schemas.audit import EventsortField
from V1.controller.audit import list_events, list_changes, get_change_by_id, get_event_by_id,audit_reports

router = APIRouter()
security = HTTPBearer()


@api_error_handler
@router.get("/events")
@access_control()
async def list_events_router(
    request: Request,
   
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    search_text: Optional[str] = Query(default=None, description="Search across username, request_id, and path"),
    user_id: Optional[int] = Query(default=None),
    method: Optional[str] = Query(default=None),
    path: Optional[str] = Query(default=None),
    status_code: Optional[int] = Query(default=None),
    request_id: Optional[str] = Query(default=None),
    start: Optional[str] = Query(default=None),
    end: Optional[str] = Query(default=None),
    sort_by: Optional[EventsortField] = Query(default=EventsortField.OCCURRED_AT),
    ascending: Optional[bool] = Query(default=False),
    is_report: Optional[bool] = Query(default=False),
    user_activity: Optional[bool] = Query(default=None),
    balance_id: Optional[int] = Query(default=None, description="Filter by balance_id from devices or processes"),
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security)
):
    return await list_events(request, db, skip, limit,search_text, user_id, method, path, status_code, request_id,balance_id, start, end, sort_by, ascending,is_report, user_activity)


@api_error_handler
@router.get("/audit-reports")
@access_control()
async def audit_reports_router(
    request: Request,
    search_text: Optional[str] = Query(default=None, description="Search across username, request_id, and path"),
    user_id: Optional[int] = Query(default=None),
    method: Optional[str] = Query(default=None),
    path: Optional[str] = Query(default=None),
    status_code: Optional[int] = Query(default=None),
    request_id: Optional[str] = Query(default=None),
    start: Optional[str] = Query(default=None),
    end: Optional[str] = Query(default=None),
    sort_by: Optional[EventsortField] = Query(default=EventsortField.OCCURRED_AT),
    ascending: Optional[bool] = Query(default=False),

    user_activity: Optional[bool] = Query(default=None),
    balance_id: Optional[int] = Query(default=None, description="Filter by balance_id from devices or processes"),
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security)
):
    return await audit_reports(request, db, search_text, user_id, method, path, status_code, request_id, balance_id, start, end, sort_by, ascending, user_activity)




@api_error_handler
@router.get("/get-event-by-id/{event_id}")
@access_control()
async def get_event_by_id_router(
    request: Request,
    event_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security)
):
    return await get_event_by_id(request, event_id, db)

@api_error_handler
@router.get("/changes")
@access_control()
async def list_changes_router(
    request: Request,
   
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    user_id: Optional[int] = Query(default=None),
    entity_name: Optional[str] = Query(default=None),
    entity_pk: Optional[str] = Query(default=None),
    operation: Optional[str] = Query(default=None),
    start: Optional[str] = Query(default=None),
    end: Optional[str] = Query(default=None),
     db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security)
):
    return await list_changes(request, db, skip, limit, user_id, entity_name, entity_pk, operation, start, end)


@api_error_handler
@router.get("/changes/{change_id}")
@access_control()
async def get_change_by_id_router(
    request: Request,
    change_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
):
    return await get_change_by_id(request, change_id, db)
