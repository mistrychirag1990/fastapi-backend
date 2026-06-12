from fastapi import APIRouter, Depends, Request, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from V1.utils.decorators import api_error_handler, access_control, swagger_module_permission_headers
from V1.modules.schemas.tenants_and_users import (
    UserOut,
    UserListData,
    UserIn,
    UsersSortField
    
)
from V1.controller.users import (
    create_user,
    get_user_by_id,
    get_all_users,
    update_user,
    delete_user
)
from typing import Optional


router = APIRouter()
security = HTTPBearer()


@router.post("/create-user",  summary="Create a new user")
@api_error_handler
@access_control()
async def create_user_router(
    request: Request,
    user_data: UserIn,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Create a new user with the following information:
    - **full_name**: User's full name (optional)
    - **email**: User's email address (required, must be unique)
    - **password**: User's password (required, minimum 6 characters)
    - **role**: User's role (optional, defaults to 'viewer')
    - **status**: User's status (optional, defaults to 'active')
    """
    return await create_user(request, user_data, db)



@router.get("/get-users", response_model=UserListData, summary="Get all users")
@api_error_handler
@access_control()
async def get_all_users_router(
    request: Request,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    status: Optional[str] = Query(None, description="Filter by user status (e.g., 'active', 'inactive')"),
    sort_by: UsersSortField = Query(default=UsersSortField.UPDATED_AT), 
    ascending: bool = Query(default=False),
    role_id: Optional[int] = Query(None, description="Filter by user role (e.g., 'admin', 'viewer')"),
    search_text: Optional[str] = Query(None, description="Search by username, full name, or email")
):
    """
    Get all users with optional filtering and pagination:
    - **skip**: Number of records to skip (for pagination)
    - **limit**: Maximum number of records to return
    - **status**: Filter by user status (optional)
    - **ascending**: Sort order (ascending by default)
    - **sort_by**: Field to sort by (optional)
    - **role_id**: Filter by user role ID (optional)
    - **search_text**: Search by username, full name, or email (optional)
    """
    return await get_all_users(request, db, skip, limit, status, ascending, sort_by, role_id, search_text)


@router.get("/get-user/{user_id}", response_model=UserOut, summary="Get user by ID")
@api_error_handler
@access_control()
async def get_user_by_id_router(
    request: Request,
    user_id: int,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Get a specific user by their ID
    """
    return await get_user_by_id(request, user_id, db)


@router.put("/update-user/{user_id}", summary="Update user")
@api_error_handler
@access_control()
async def update_user_router(
    request: Request,
    user_id: int,
    user_data: UserIn,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Update a user's information:
    - **full_name**: User's full name (optional)
    - **email**: User's email address (optional)
    - **role**: User's role (optional)
    - **status**: User's status (optional)
    
    Note: If status is changed to inactive, the user will be automatically logged out
    """
    return await update_user(request, user_id, user_data, db)


@router.delete("/delete-user/{user_id}", summary="Delete user")
@api_error_handler
@access_control()
async def delete_user_router(
    request: Request,
    user_id: int,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Delete a user (soft delete - sets status to inactive and logs them out)
    
    Note: You cannot delete your own account
    """
    return await delete_user(request, user_id, db)
