from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from fastapi import File, UploadFile,Request,Query
from sqlalchemy.ext.asyncio import AsyncSession
from V1.controller.devices import get_device_by_id,create_device,update_device,delete_device,get_devices
from typing import List,Optional

from V1.modules.schemas.devices import DeviceIn,DeviceOut,DeviceSortField,DeviceListOut
from V1.utils.decorators import api_error_handler,access_control,swagger_module_permission_headers

router = APIRouter()
security = HTTPBearer()



@api_error_handler
@router.get("/get-device/{device_id}",response_model=DeviceOut)
@access_control()
async def get_device_by_id_router(
    request: Request,
    device_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers)):
    return await get_device_by_id(request,device_id, db)

@api_error_handler
@router.get("/get-devices",response_model=DeviceListOut)
@access_control()
async def get_devices_router(request: Request,db: AsyncSession = Depends(get_db),
                             skip: int = Query(default=0, ge=0), 
                             limit: int = Query(default=10, ge=1, le=100), 
                             sort_by: DeviceSortField = Query(default=DeviceSortField.UPDATED_AT), 
                             ascending: bool = Query(default=False), 
                             search_text: Optional[str] = Query(default=None),
                             security: HTTPAuthorizationCredentials = Depends(security),
                             _: None = Depends(swagger_module_permission_headers)):
    return await get_devices(request,db,skip,limit,sort_by,ascending,search_text)

@api_error_handler
@router.post("/create-device")
@access_control()
async def create_device_router(request: Request,device_data: DeviceIn, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security),
                               _: None = Depends(swagger_module_permission_headers)):
    return await create_device(request,device_data, db)

@api_error_handler
@router.put("/update-device/{id}")
@access_control()
async def update_device_router(request: Request,id: int, device_data: DeviceIn, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security),
                               _: None = Depends(swagger_module_permission_headers)):
    return await update_device(request,id, device_data, db)

@api_error_handler
@router.delete("/delete-device/{device_id}")
@access_control()
async def delete_device_router(request: Request,device_id: int, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security),
                               _: None = Depends(swagger_module_permission_headers)):
    return await delete_device(request,device_id, db)




