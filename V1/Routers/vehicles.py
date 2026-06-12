from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from fastapi import File, UploadFile,Request,Query
from sqlalchemy.ext.asyncio import AsyncSession
from V1.controller.vehicles import get_vehicle_by_id,get_vehicles,create_vehicle,update_vehicle,delete_vehicle
from typing import List,Optional

from V1.modules.schemas.vehicles import VehicleIn,VehicleOut,VehicleSortField,VehicleListOut
from V1.utils.decorators import api_error_handler,access_control,swagger_module_permission_headers

router = APIRouter()
security = HTTPBearer()



@api_error_handler
@router.get("/get-vehicle/{vehicle_id}",response_model=VehicleOut)
@access_control()
async def get_vehicle_by_id_router(
    request: Request,
    vehicle_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers)):
    return await get_vehicle_by_id(request,vehicle_id, db)

@api_error_handler
@router.get("/get-vehicles",response_model=VehicleListOut)
@access_control()
async def get_vehicles_router(request: Request,db: AsyncSession = Depends(get_db),
                             skip: int = Query(default=0, ge=0), 
                             limit: int = Query(default=10, ge=1, le=100), 
                             sort_by: VehicleSortField = Query(default=VehicleSortField.UPDATED_AT), 
                             ascending: bool = Query(default=False), 
                             search_text: Optional[str] = Query(default=None),
                             is_active: Optional[bool] = Query(default=None),
                             security: HTTPAuthorizationCredentials = Depends(security),
                             _: None = Depends(swagger_module_permission_headers)):
    return await get_vehicles(request,db,skip,limit,sort_by,ascending,search_text,is_active)

@api_error_handler
@router.post("/create-vehicle")
@access_control()
async def create_vehicle_router(request: Request,vehicle_data: VehicleIn, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security),
                               _: None = Depends(swagger_module_permission_headers)):
    return await create_vehicle(request,vehicle_data, db)

@api_error_handler
@router.put("/update-vehicle/{id}")
@access_control()
async def update_vehicle_router(request: Request,id: int, vehicle_data: VehicleIn, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security),
                               _: None = Depends(swagger_module_permission_headers)):
    return await update_vehicle(request,id, vehicle_data, db)

@api_error_handler
@router.delete("/delete-vehicle/{vehicle_id}")
@access_control()
async def delete_vehicle_router(request: Request,vehicle_id: int, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security),
                               _: None = Depends(swagger_module_permission_headers)):
    return await delete_vehicle(request,vehicle_id, db)




