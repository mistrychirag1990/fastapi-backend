from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from fastapi import File, UploadFile,Request,Query
from sqlalchemy.ext.asyncio import AsyncSession
from V1.controller.permissions import get_permission_by_id,create_permission,update_permission,get_permissions,delete_permission
from typing import List,Optional

from V1.modules.schemas.tenants_and_users import PermissionsIn,PermissionsOut,PermissionsSortField,PermissionsListOut
from V1.utils.decorators import api_error_handler, access_control

router = APIRouter()
security = HTTPBearer()



@api_error_handler
@router.get("/get-permission/{permission_id}",response_model=PermissionsOut)
async def get_permission_by_id_router(
    request: Request,
    permission_id: int,
    db: AsyncSession = Depends(get_db)):
    return await get_permission_by_id(request,permission_id, db)

@api_error_handler
@router.get("/get-permissions",response_model=PermissionsListOut)
async def get_permissions_router(request: Request,db: AsyncSession = Depends(get_db),
                            #  skip: int = Query(default=0, ge=0), 
                            #  limit: int = Query(default=10, ge=1, le=100), 
                             sort_by: PermissionsSortField = Query(default=PermissionsSortField.UPDATED_AT), 
                             ascending: bool = Query(default=True), 
                            
                             search_text: Optional[str] = Query(default=None)):
    return await get_permissions(request,db,sort_by,ascending,search_text)

@api_error_handler
@router.post("/create-permission")
async def create_permission_router(request: Request,permission_data: PermissionsIn, db: AsyncSession = Depends(get_db)):
    return await create_permission(request,permission_data, db)

@api_error_handler
@router.put("/update-permission/{id}")
async def update_permission_router(request: Request,id: int, permission_data: PermissionsIn, db: AsyncSession = Depends(get_db)):
    return await update_permission(request,id, permission_data, db)

@api_error_handler
@router.delete("/delete-permission/{id}")
async def delete_permission_router(request: Request,id: int, db: AsyncSession = Depends(get_db)):
    return await delete_permission(request,id, db)



