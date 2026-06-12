from fastapi import APIRouter, Depends, Request, Query
from V1.utils.db import get_db
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.decorators import access_control
from V1.modules.schemas.process import CustomPrefixIn, CustomPrefixOut, CustomPrefixListData
from typing import Optional
from V1.controller.custom_prefix import get_all_custom_prefixes, create_custom_prefix

router = APIRouter()
security = HTTPBearer()


@router.get("/", response_model=CustomPrefixListData)
async def get_custom_prefixes(
    request: Request,
    db = Depends(get_db),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Get all custom prefixes for the current tenant
    
    - **skip**: Number of records to skip (for pagination)
    - **limit**: Maximum number of records to return (for pagination)
    - Returns paginated list of custom prefixes
    """
    return await get_all_custom_prefixes(request, db, skip, limit)

@router.post("/", response_model=dict)
async def create_new_custom_prefix(
    request: Request,
    custom_prefix_data: CustomPrefixIn,
    db = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Create a new custom prefix for the current tenant
    
    - **prefix**: The custom prefix string (e.g., "TCK-D")
    - Returns the created custom prefix data
    - Validates that prefix doesn't already exist for the tenant
    """
    return await create_custom_prefix(request, custom_prefix_data, db)