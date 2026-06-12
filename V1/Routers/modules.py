from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from fastapi import File, UploadFile,Request,Query
from sqlalchemy.ext.asyncio import AsyncSession
from V1.controller.modules import get_module_by_id,get_modules,create_module,update_module,delete_module
from typing import List,Optional

from V1.modules.schemas.tenants_and_users import ModulesIn,ModulesOut,ModulesSortField,ModulesListOut
from V1.utils.decorators import api_error_handler

router = APIRouter()
security = HTTPBearer()



@api_error_handler
@router.get("/get-module/{module_id}",response_model=ModulesOut)
async def get_module_by_id_router(
    request: Request,
    module_id: int,
    db: AsyncSession = Depends(get_db)):
    return await get_module_by_id(request,module_id, db)

@api_error_handler
@router.get("/get-modules",response_model=ModulesListOut)
async def get_modules_router(request: Request,db: AsyncSession = Depends(get_db),
                            #  skip: int = Query(default=0, ge=0), 
                            #  limit: int = Query(default=10, ge=1, le=100), 
                             sort_by: ModulesSortField = Query(default=ModulesSortField.UPDATED_AT), 
                             ascending: bool = Query(default=False), 
                             status: bool = Query(default=None),
                             search_text: Optional[str] = Query(default=None)):
    return await get_modules(request,db,sort_by,ascending,status,search_text)

@api_error_handler
@router.post("/create-module")
async def create_module_router(request: Request,module_data: ModulesIn, db: AsyncSession = Depends(get_db)):
    return await create_module(request,module_data, db)

@api_error_handler
@router.put("/update-module/{id}")
async def update_module_router(request: Request,id: int, module_data: ModulesIn, db: AsyncSession = Depends(get_db)):
    return await update_module(request,id, module_data, db)

@api_error_handler
@router.delete("/delete-module/{id}")
async def delete_module_router(request: Request,id: int, db: AsyncSession = Depends(get_db)):
    return await delete_module(request,id, db)



