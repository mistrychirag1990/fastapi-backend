from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from fastapi import File, UploadFile,Request,Query
from sqlalchemy.ext.asyncio import AsyncSession
from V1.controller.rights import get_permissions_by_role_id,create_update_role_module_permissions
from typing import List,Optional

from V1.modules.schemas.tenants_and_users import RoleModulePermissionsIn,RolePermissionsResponse,RoleModulePermissionsSortField
from V1.utils.decorators import api_error_handler, access_control, swagger_module_permission_headers


router = APIRouter()
security = HTTPBearer()



@router.get("/get-role-permissions/{role_id}",response_model=RolePermissionsResponse)
@api_error_handler
@access_control()
async def get_role_permissions_by_id_router(
    request: Request,
    role_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    return await get_permissions_by_role_id(request,role_id, db)


@router.post("/create-update-role-permissions/{role_id}")
@api_error_handler
@access_control()
async def create_update_role_permissions_router(request: Request,role_id: int,role_module_permissions_data: List[RoleModulePermissionsIn], db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security), _: None = Depends(swagger_module_permission_headers)):
    return await create_update_role_module_permissions(request,role_id,role_module_permissions_data, db)


@router.post("/manual-create-update-role-permissions/{role_id}")
@api_error_handler
@access_control()
async def manual_create_update_role_permissions_router(request: Request,role_id: int,role_module_permissions_data: List[RoleModulePermissionsIn], db: AsyncSession = Depends(get_db), _: None = Depends(swagger_module_permission_headers)):
    return await create_update_role_module_permissions(request,role_id,role_module_permissions_data, db)



