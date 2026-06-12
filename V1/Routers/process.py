from fastapi import APIRouter, Depends, Request, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from V1.controller.process import (
    get_process_detail_by_id,
    get_process_weight_by_id,
    create_process_detail,
    update_process_detail,
    delete_process_detail,
    get_process_details
)
from typing import Optional

from V1.modules.schemas.process import (
    ProcessDetailIn,
    ProcessDetailOut,
    ProcessWeightOut,
    ProcessDetailSortField,
    ProcessDetailListData
)
from V1.utils.decorators import api_error_handler, access_control, swagger_module_permission_headers

router = APIRouter()
security = HTTPBearer()


@api_error_handler
@router.get("/get-process-weight/{process_detail_id}/{weight_id}")
@access_control()
async def get_process_weight_by_id_router(
    request: Request,
    process_detail_id: int,
    weight_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers)
):
    return await get_process_weight_by_id(request, process_detail_id, weight_id, db)


@api_error_handler
@router.get("/get-process-detail/{process_detail_id}", response_model=ProcessDetailOut)
@access_control()
async def get_process_detail_by_id_router(
    request: Request,
    process_detail_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers)
):
    return await get_process_detail_by_id(request, process_detail_id, db)


@api_error_handler
@router.get("/get-process-details", response_model=ProcessDetailListData)
@access_control()
async def get_process_details_router(
    request: Request,
    db: AsyncSession = Depends(get_db),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    sort_by: ProcessDetailSortField = Query(default=ProcessDetailSortField.UPDATED_AT),
    ascending: bool = Query(default=False),
    search_text: Optional[str] = Query(default=None),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers)
):
    return await get_process_details(request, db, skip, limit, sort_by, ascending, search_text)


@api_error_handler
@router.post("/create-process-detail")
@access_control()
async def create_process_detail_router(
    request: Request,
    process_data: ProcessDetailIn,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers)
):
    return await create_process_detail(request, process_data, db)


@api_error_handler
@router.put("/update-process-detail/{id}")
@access_control()
async def update_process_detail_router(
    request: Request,
    id: int,
    process_data: ProcessDetailIn,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers)
):
    return await update_process_detail(request, id, process_data, db)


@api_error_handler
@router.delete("/delete-process-detail/{process_detail_id}")
@access_control()
async def delete_process_detail_router(
    request: Request,
    process_detail_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers)
):
    return await delete_process_detail(request, process_detail_id, db)
