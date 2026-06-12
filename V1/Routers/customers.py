from fastapi import APIRouter, Depends, Request, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from V1.utils.decorators import api_error_handler, access_control, swagger_module_permission_headers
from V1.modules.schemas.customers import (
    CustomerOut,
    CustomerListData,
    CustomerIn
)
from V1.controller.customers import (
    create_customers,
    get_customers_by_id,
    get_all_customers,
    update_customers,
    delete_customers
)
from typing import Optional


router = APIRouter()
security = HTTPBearer()


@router.post("/create-customer", summary="Create a new customer")
@api_error_handler
@access_control()
async def create_customer_router(
    request: Request,
    customer_data: CustomerIn,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Create a new customer with the following information:
    - **customer_code**: Customer code (optional, must be unique)
    - **name**: Customer/Company name (optional)
    - **address_line1**: Address line 1 (optional)
    - **address_line2**: Address line 2 (optional)
    - **city**: City (optional)
    - **state**: State (optional)
    - **country**: Country (optional)
    - **pincode**: Pincode/ZIP code (optional)
    - **contact_person**: Contact person name (optional)
    - **contact_phone**: Contact phone number (optional)
    - **contact_email**: Contact email address (optional, must be unique)
    - **is_active**: Active status (optional, default: True)
    """
    return await create_customers(request, customer_data, db)


@router.get("/get-customers", response_model=CustomerListData, summary="Get all customers")
@api_error_handler
@access_control()
async def get_all_customers_router(
    request: Request,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    search_text: Optional[str] = Query(None, description="Search by customer name, contact email, or contact phone"),
    active: Optional[bool] = Query(None, description="Filter by active status")
):
    """
    Get all customers with optional search and pagination:
    - **skip**: Number of records to skip (for pagination)
    - **limit**: Maximum number of records to return
    - **search**: Search by customer name, contact email, or contact phone (optional)
    """
    return await get_all_customers(request, db, skip, limit, search_text, active)


@router.get("/get-customer/{customer_id}", response_model=CustomerOut, summary="Get customer by ID")
@api_error_handler
@access_control()
async def get_customer_by_id_router(
    request: Request,
    customer_id: int,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Get a specific customer by their ID
    """
    return await get_customers_by_id(request, customer_id, db)


@router.put("/update-customer/{customer_id}", summary="Update customer")
@api_error_handler
@access_control()
async def update_customer_router(
    request: Request,
    customer_id: int,
    customer_data: CustomerIn,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Update a customer's information:
    - **customer_code**: Customer code (optional, must be unique)
    - **name**: Customer/Company name (optional)
    - **address_line1**: Address line 1 (optional)
    - **address_line2**: Address line 2 (optional)
    - **city**: City (optional)
    - **state**: State (optional)
    - **country**: Country (optional)
    - **pincode**: Pincode/ZIP code (optional)
    - **contact_person**: Contact person name (optional)
    - **contact_phone**: Contact phone number (optional)
    - **contact_email**: Contact email address (optional, must be unique)
    - **is_active**: Active status (optional)
    """
    return await update_customers(request, customer_id, customer_data, db)


@router.delete("/delete-customer/{customer_id}", summary="Delete customer")
@api_error_handler
@access_control()
async def delete_customer_router(
    request: Request,
    customer_id: int,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    _: None = Depends(swagger_module_permission_headers),
):
    """
    Delete a customer (hard delete - permanently removes the customer and all associated devices)
    
    Warning: This will also delete all devices associated with this customer due to CASCADE delete
    """
    return await delete_customers(request, customer_id, db)
