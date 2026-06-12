from fastapi import APIRouter, Depends, Request, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from V1.utils.decorators import api_error_handler, access_control, swagger_module_permission_headers
from V1.modules.schemas.drivers import (
    DriverOut,
    DriverListData,
    DriverIn
)
from V1.controller.drivers import (
    create_drivers,
    get_drivers_by_id,
    get_all_drivers,
    update_drivers,
    delete_drivers
)
from typing import Optional


router = APIRouter()
security = HTTPBearer()


@router.post("/create-driver", summary="Create a new driver")
@api_error_handler
@access_control()
async def create_driver_router(
    request: Request,
    driver_data: DriverIn,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Create a new driver with the following information:
    - **driver_code**: Driver code (optional, must be unique)
    - **name**: Driver name (optional)
    - **mobile**: Mobile number (optional)
    - **license_no**: License number (optional, must be unique)
    - **customer_id**: Associated customer ID (optional)
    - **is_active**: Active status (optional, default: True)
    """
    return await create_drivers(request, driver_data, db)


@router.get("/get-drivers", response_model=DriverListData, summary="Get all drivers")
@api_error_handler
@access_control()
async def get_all_drivers_router(
    request: Request,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    search_text: Optional[str] = Query(None, description="Search by driver name, code, mobile, or license number"),
    is_active: Optional[bool] = Query(None, description="Filter by active status")
):
    """
    Get all drivers with optional search and pagination:
    - **skip**: Number of records to skip (for pagination)
    - **limit**: Maximum number of records to return
    - **search**: Search by driver name, code, mobile, or license number (optional)
    """
    return await get_all_drivers(request, db, skip, limit, search_text, is_active)


@router.get("/get-driver/{driver_id}", response_model=DriverOut, summary="Get driver by ID")
@api_error_handler
@access_control()
async def get_driver_by_id_router(
    request: Request,
    driver_id: int,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Get a specific driver by their ID
    """
    return await get_drivers_by_id(request, driver_id, db)


@router.put("/update-driver/{driver_id}", summary="Update driver")
@api_error_handler
@access_control()
async def update_driver_router(
    request: Request,
    driver_id: int,
    driver_data: DriverIn,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Update a driver's information:
    - **driver_code**: Driver code (optional, must be unique)
    - **name**: Driver name (optional)
    - **mobile**: Mobile number (optional)
    - **license_no**: License number (optional, must be unique)
    - **customer_id**: Associated customer ID (optional)
    - **is_active**: Active status (optional)
    """
    return await update_drivers(request, driver_id, driver_data, db)


@router.delete("/delete-driver/{driver_id}", summary="Delete driver")
@api_error_handler
@access_control()
async def delete_driver_router(
    request: Request,
    driver_id: int,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Delete a driver (hard delete - permanently removes the driver)
    """
    return await delete_drivers(request, driver_id, db)
