from fastapi import APIRouter, Depends, Request, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from V1.utils.decorators import api_error_handler
from V1.modules.schemas.tenants_and_users import (
    TenantIn,
    TenantListData,
    UserIn
)
from V1.controller.tenants import (
    create_tenant,
    get_tenant_by_id,
    get_all_tenants,
    update_tenant,
    delete_tenant,
    create_tenant_user
)
from typing import Optional


router = APIRouter()
security = HTTPBearer()


@api_error_handler
@router.post("/", summary="Create a new tenant")
async def create_tenant_router(
    request: Request,
    tenant_data: TenantIn,
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new tenant with the following information:
    - **code**: Unique tenant code (required)
    - **legal_name**: Legal name of the tenant (optional)
    - **trade_name**: Trade name of the tenant (optional)
    - **address_line1**: Address line 1 (optional)
    - **address_line2**: Address line 2 (optional)
    - **city**: City (optional)
    - **state**: State (optional)
    - **country**: Country (optional)
    - **pincode**: Pincode (optional)
    - **timezone**: Timezone (optional, defaults to 'UTC')
    - **default_language**: Default language (optional, defaults to 'en')
    - **status**: Tenant status (optional, defaults to 'trial')
    - **subscription**: Optional subscription details
    """
    return await create_tenant(request, tenant_data, db)


@api_error_handler
@router.get("/", response_model=TenantListData, summary="Get all tenants")
async def get_all_tenants_router(
    request: Request,
    db: AsyncSession = Depends(get_db),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    status: Optional[str] = Query(None, description="Filter by tenant status (e.g., 'active', 'trial', 'suspended', 'closed')")
):
    """
    Get all tenants with optional filtering and pagination:
    - **skip**: Number of records to skip (for pagination)
    - **limit**: Maximum number of records to return
    - **status**: Filter by tenant status (optional)
    
    Returns tenants with their subscription data.
    """
    return await get_all_tenants(request, db, skip, limit, status)


@api_error_handler
@router.get("/{tenant_id}", summary="Get tenant by ID")
async def get_tenant_by_id_router(
    request: Request,
    tenant_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific tenant by their ID, including subscription data.
    """
    return await get_tenant_by_id(request, tenant_id, db)


@api_error_handler
@router.put("/{tenant_id}", summary="Update tenant")
async def update_tenant_router(
    request: Request,
    tenant_id: int,
    tenant_data: TenantIn,
    db: AsyncSession = Depends(get_db)
):
    """
    Update a tenant's information:
    - **code**: Unique tenant code (optional)
    - **legal_name**: Legal name of the tenant (optional)
    - **trade_name**: Trade name of the tenant (optional)
    - **address_line1**: Address line 1 (optional)
    - **address_line2**: Address line 2 (optional)
    - **city**: City (optional)
    - **state**: State (optional)
    - **country**: Country (optional)
    - **pincode**: Pincode (optional)
    - **timezone**: Timezone (optional)
    - **default_language**: Default language (optional)
    - **status**: Tenant status (optional)
    
    Note: Code must be unique if changed.
    """
    return await update_tenant(request, tenant_id, tenant_data, db)


@api_error_handler
@router.delete("/{tenant_id}", summary="Delete tenant")
async def delete_tenant_router(
    request: Request,
    tenant_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a tenant (soft delete - sets status to 'closed').
    
    This will also cascade to related subscriptions, roles, and users.
    """
    return await delete_tenant(request, tenant_id, db)


@api_error_handler
@router.post("/create-tenant-user",  summary="Create a new user")
async def create_tenant_user_router(
    request: Request,
    user_data: UserIn,
    db: AsyncSession = Depends(get_db)
    
):
    """
    Create a new user with the following information:
    - **full_name**: User's full name (optional)
    - **email**: User's email address (required, must be unique)
    - **password**: User's password (required, minimum 6 characters)
    - **role**: User's role (optional, defaults to 'viewer')
    - **status**: User's status (optional, defaults to 'active')
    """
    return await create_tenant_user(request, user_data, db)
