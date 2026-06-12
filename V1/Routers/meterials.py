from fastapi import APIRouter, Depends, Request, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from V1.utils.decorators import api_error_handler, access_control, swagger_module_permission_headers
from V1.modules.schemas.meterials import (
    MaterialOut,
    MaterialListData,
    MaterialIn
)
from V1.controller.meterials import (
    create_materials,
    get_materials_by_id,
    get_all_materials,
    update_materials,
    delete_materials
)
from typing import Optional


router = APIRouter()
security = HTTPBearer()


@router.post("/create-material", summary="Create a new material")
@api_error_handler
@access_control()
async def create_material_router(
    request: Request,
    material_data: MaterialIn,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Create a new material with the following information:
    - **material_code**: Material code (optional, must be unique)
    - **name**: Material name (optional)
    - **description**: Material description (optional)
    - **uom**: Unit of measurement - MT, KG, BAG (optional)
    - **is_batch_weighing_allowed**: Allow batch weighing (optional)
    - **is_active**: Active status (optional, default: True)
    """
    return await create_materials(request, material_data, db)


@router.get("/get-materials", response_model=MaterialListData, summary="Get all materials")
@api_error_handler
@access_control()
async def get_all_materials_router(
    request: Request,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    search_text: Optional[str] = Query(None, description="Search by material name, code, or description"),
    is_active: Optional[bool] = Query(None, description="Filter by active status")
):
    """
    Get all materials with optional search and pagination:
    - **skip**: Number of records to skip (for pagination)
    - **limit**: Maximum number of records to return
    - **search**: Search by material name, code, or description (optional)
    """
    return await get_all_materials(request, db, skip, limit, search_text, is_active)


@router.get("/get-material/{material_id}", response_model=MaterialOut, summary="Get material by ID")
@api_error_handler
@access_control()
async def get_material_by_id_router(
    request: Request,
    material_id: int,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Get a specific material by its ID
    """
    return await get_materials_by_id(request, material_id, db)


@router.put("/update-material/{material_id}", summary="Update material")
@api_error_handler
@access_control()
async def update_material_router(
    request: Request,
    material_id: int,
    material_data: MaterialIn,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Update a material's information:
    - **material_code**: Material code (optional, must be unique)
    - **name**: Material name (optional)
    - **description**: Material description (optional)
    - **uom**: Unit of measurement - MT, KG, BAG (optional)
    - **is_batch_weighing_allowed**: Allow batch weighing (optional)
    - **is_active**: Active status (optional)
    """
    return await update_materials(request, material_id, material_data, db)


@router.delete("/delete-material/{material_id}", summary="Delete material")
@api_error_handler
@access_control()
async def delete_material_router(
    request: Request,
    material_id: int,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Delete a material (hard delete - permanently removes the material)
    """
    return await delete_materials(request, material_id, db)
