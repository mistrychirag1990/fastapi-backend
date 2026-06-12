from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from fastapi import File, UploadFile,Request,Query
from sqlalchemy.ext.asyncio import AsyncSession
from V1.controller.wscale_machine import ping_host,fetch_weight
from typing import List,Optional,Literal
from V1.utils.decorators import api_error_handler




router = APIRouter()
security = HTTPBearer()

@api_error_handler
@router.post("/ping/{device_id}")
async def ping_host_router(request: Request,device_id: int, db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security)):
    return await ping_host(request,device_id, db)

@api_error_handler
@router.post("/fetch-weight/{device_id}")
async def fetch_weight_router(request: Request,device_id: int,type: Optional[Literal["tare_weight", "gross_weight"]] = Query(None), db: AsyncSession = Depends(get_db),security: HTTPAuthorizationCredentials = Depends(security)):
    return await fetch_weight(request,device_id,type, db)