from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from V1.controller.camera_capture import capture_camera_snapshot, get_image_base64
from V1.utils.decorators import api_error_handler

router = APIRouter()
security = HTTPBearer()

@api_error_handler
@router.get("/capture-snapshot/{cctv_settings_id}")
async def capture_camera_snapshot_router(
    request: Request,
    cctv_settings_id: int,
    db: AsyncSession = Depends(get_db),
    security: HTTPAuthorizationCredentials = Depends(security)
    
):
    return await capture_camera_snapshot(request, cctv_settings_id, db)

@api_error_handler
@router.get("/get-image/{file_path:path}")
async def get_image_base64_router(
    request: Request,
    file_path: str,
    security: HTTPAuthorizationCredentials = Depends(security)
):
    return await get_image_base64(request, file_path)