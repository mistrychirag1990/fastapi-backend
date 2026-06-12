from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from fastapi import File, UploadFile,Request,Query
from sqlalchemy.ext.asyncio import AsyncSession
from V1.controller.cctv_settings import get_cctv_settings_by_id,create_cctv_settings,update_cctv_settings,delete_cctv_settings,get_cctv_settings_list
from typing import List,Optional

from V1.modules.schemas.cctv_settings import CCTVSettingsIn,CCTVSettingsOut,CCTVSettingsSortField,CCTVSettingsListOut
from V1.utils.decorators import api_error_handler,access_control,swagger_module_permission_headers

router = APIRouter()
security = HTTPBearer()



@api_error_handler
@router.get("/get-cctv-settings/{cctv_settings_id}",response_model=CCTVSettingsOut)
@access_control()
async def get_cctv_settings_by_id_router(
    request: Request,
    cctv_settings_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers)):
    return await get_cctv_settings_by_id(request,cctv_settings_id, db)

@api_error_handler
@router.get("/get-cctv-settings",response_model=CCTVSettingsListOut)
@access_control()
async def get_cctv_settings_router(request: Request,db: AsyncSession = Depends(get_db),
                             skip: int = Query(default=0, ge=0), 
                             limit: int = Query(default=10, ge=1, le=100), 
                             sort_by: CCTVSettingsSortField = Query(default=CCTVSettingsSortField.UPDATED_AT), 
                             ascending: bool = Query(default=False), 
                             search_text: Optional[str] = Query(default=None),
                             security: HTTPAuthorizationCredentials = Depends(security),
                             _: None = Depends(swagger_module_permission_headers)):
    return await get_cctv_settings_list(request,db,skip,limit,sort_by,ascending,search_text)

@api_error_handler
@router.post("/create-cctv-settings")
@access_control()
async def create_cctv_settings_router(request: Request,cctv_settings_data: CCTVSettingsIn, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security),
                               _: None = Depends(swagger_module_permission_headers)):
    return await create_cctv_settings(request,cctv_settings_data, db)

@api_error_handler
@router.put("/update-cctv-settings/{id}")
@access_control()
async def update_cctv_settings_router(request: Request,id: int, cctv_settings_data: CCTVSettingsIn, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security),
                               _: None = Depends(swagger_module_permission_headers)):
    return await update_cctv_settings(request,id, cctv_settings_data, db)

@api_error_handler
@router.delete("/delete-cctv-settings/{id}")
@access_control()
async def delete_cctv_settings_router(request: Request,id: int, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security),
                               _: None = Depends(swagger_module_permission_headers)):
    return await delete_cctv_settings(request,id, db)