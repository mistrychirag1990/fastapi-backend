from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from fastapi import File, UploadFile,Request,Query
from sqlalchemy.ext.asyncio import AsyncSession
from V1.controller.roles import get_role_by_id,create_role,update_role,get_roles,delete_role
from typing import List,Optional

from V1.modules.schemas.tenants_and_users import RolesIn,RolesOut,RolesSortField,RolesListOut
from V1.utils.decorators import api_error_handler, access_control, swagger_module_permission_headers


router = APIRouter()
security = HTTPBearer()



@router.get("/get-role/{role_id}",response_model=RolesOut)
@api_error_handler
@access_control()
async def get_role_by_id_router(
    request: Request,
    role_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    return await get_role_by_id(request,role_id, db)

@router.get("/get-roles",response_model=RolesListOut)
@api_error_handler
@access_control()
async def get_roles_router(request: Request,db: AsyncSession = Depends(get_db),
                             skip: int = Query(default=0, ge=0), 
                             limit: int = Query(default=10, ge=1, le=100), 
                             sort_by: RolesSortField = Query(default=RolesSortField.UPDATED_AT), 
                             ascending: bool = Query(default=False), 
                             is_active: bool = Query(default=None),
                             search_text: Optional[str] = Query(default=None),
                             security: HTTPAuthorizationCredentials = Depends(security),
                             _: None = Depends(swagger_module_permission_headers),
):
    return await get_roles(request,db,skip,limit,sort_by,ascending,is_active,search_text)

@router.post("/create-role")
@api_error_handler
@access_control()
async def create_role_router(request: Request,role_data: RolesIn, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security), _: None = Depends(swagger_module_permission_headers)):
    return await create_role(request,role_data, db)

@router.put("/update-role/{id}")
@api_error_handler
@access_control()
async def update_role_router(request: Request,id: int, role_data: RolesIn, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security), _: None = Depends(swagger_module_permission_headers)):
    return await update_role(request,id, role_data, db)

@router.delete("/delete-role/{id}")
@api_error_handler
@access_control()
async def delete_role_router(request: Request,id: int, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security), _: None = Depends(swagger_module_permission_headers)):
    return await delete_role(request,id, db)



