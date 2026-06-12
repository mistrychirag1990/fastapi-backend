from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from V1.utils.db import get_db
from V1.utils.decorators import api_error_handler, access_control, swagger_module_permission_headers
from V1.controller.dashboard import get_dashboard_counts
from V1.modules.schemas.dashboard import DashboardCountsOut


router = APIRouter()
security = HTTPBearer()


@router.get("/get-dashboard", response_model=DashboardCountsOut)
@api_error_handler
@access_control()
async def get_dashboard_router(
    request: Request,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    return await get_dashboard_counts(request, db)
