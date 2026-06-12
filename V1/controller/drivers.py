from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select, func
from sqlalchemy.orm import joinedload
from V1.modules.models.drivers import Drivers
from V1.modules.models.customers import Customers
from V1.modules.models.process import ProcessDetail
from V1.modules.schemas.drivers import (
    DriverIn,
    DriverOut, 
    DriverListData
)
from datetime import datetime, timezone
import traceback
from typing import Optional
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import (
    DRIVER_CREATED, DRIVER_UPDATED, DRIVER_DELETED,
    DRIVER_FETCHED, DRIVER_LIST_FETCHED, DRIVER_NOT_FOUND,
    CLICKED_ADD_DRIVER, CLICKED_EDIT_DRIVER, CLICKED_DELETE_DRIVER
)

def _build_filter_message(base_msg: str, **filters) -> str:
    """Build dynamic message based on applied filters"""
    filter_parts = []
    
    # Add search filter
    if filters.get('search'):
        filter_parts.append(f"search='{filters['search']}'")

    if filters.get('active') is not None:
        filter_parts.append(f"active={filters['active']}")
    
    # Build final message
    if filter_parts:
        return f"{base_msg} with filters: {', '.join(filter_parts)}"
    return base_msg


async def create_drivers(request, drivers_data: DriverIn, db):
    """
    Create a new driver
    """
    try:
        user = request.state.user
        tenant_id = int(user.get('tenant_id'))
        
        # Check if driver code already exists (if provided)
        if drivers_data.driver_code:
            result = await db.execute(
                select(Drivers).where(Drivers.driver_code == drivers_data.driver_code)
            )
            existing_code = result.scalar_one_or_none()
            
            if existing_code:
                raise BadRequestAPIError(
                    message="Driver with this code already exists",
                    msg=f"{CLICKED_ADD_DRIVER} but driver with code '{drivers_data.driver_code}' already exists"
                )
        
        # Check if license number already exists (if provided)
        if drivers_data.license_no:
            result = await db.execute(
                select(Drivers).where(Drivers.license_no == drivers_data.license_no)
            )
            existing_license = result.scalar_one_or_none()
            
            if existing_license:
                raise BadRequestAPIError(
                    message="Driver with this license number already exists",
                    msg=f"{CLICKED_ADD_DRIVER} but driver with license number '{drivers_data.license_no}' already exists"
                )
        
        # Create new driver using schema method
        driver_dict = drivers_data.create_new()
        driver_dict['tenant_id'] = tenant_id
        new_driver = Drivers(**driver_dict)
        
        db.add(new_driver)
        await db.commit()
        await db.refresh(new_driver)
        
        # Audit: CREATE
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_driver)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")),
                username=user.get("username"),
                entity_name="Drivers",
                entity_pk=str(new_driver.id),
                operation="CREATE",
                before_json=None,
                after_json=after_dict,
                changed_keys=list(after_dict.keys()) if after_dict else None,
                reason=request.headers.get('X-Change-Reason'),
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        # Convert ORM object to Pydantic model
        driver_dict = DriverOut.model_validate(new_driver).model_dump()
        if new_driver.customer_id:
            customer_result = await db.execute(
                select(Customers).where(Customers.id == new_driver.customer_id)
            )
            customer = customer_result.scalar_one_or_none()
            if customer:
                driver_dict['customer_code'] = customer.customer_code
                driver_dict['customer_name'] = customer.name
        driver_out = DriverOut(**driver_dict)
        return {
            "msg": DRIVER_CREATED(driver_name=new_driver.name),
            "data": driver_out
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to create driver",
            status_code=500,
            details=f"Failed to create driver: {str(e)}",
            msg=f"{CLICKED_ADD_DRIVER} but failed to create driver: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_drivers_by_id(request, driver_id: int, db):
    """
    Get a driver by ID with customer details
    """
    try:
        result = await db.execute(
            select(Drivers)
            .options(joinedload(Drivers.customer))
            .where(Drivers.id == driver_id)
        )
        driver = result.scalar_one_or_none()
        
        if not driver:
            raise NotFoundAPIError(
                message=f"Driver with id {driver_id} not found",
                msg=DRIVER_NOT_FOUND()
            )
        
        # Convert ORM object to Pydantic model and add customer details
        driver_dict = DriverOut.model_validate(driver).model_dump()
        if driver.customer:
            driver_dict['customer_code'] = driver.customer.customer_code
            driver_dict['customer_name'] = driver.customer.name
        
        driver_out = DriverOut(**driver_dict)
        driver_out.msg = DRIVER_FETCHED(driver_name=driver.name)
        return driver_out
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to fetch driver data",
            status_code=500,
            details=f"Failed to fetch driver data: {str(e)}",
            msg=f"{DRIVER_FETCHED()} but failed to fetch driver data: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_all_drivers(request, db, skip: int = 0, limit: int = 100, search_text: Optional[str] = None, active: Optional[bool] = None):
    """
    Get all drivers with optional search and pagination, including customer details
    """
    try:
        # Build base query with filters and join customer
        query = select(Drivers).options(joinedload(Drivers.customer))
        
        if active is not None:
            query = query.where(Drivers.is_active == active)
        
        # Build search conditions once
        search_conditions = None
        if search_text:
            search_conditions = (
                (Drivers.name.ilike(f"%{search_text}%")) |
                (Drivers.driver_code.ilike(f"%{search_text}%")) |
                (Drivers.mobile.ilike(f"%{search_text}%")) |
                (Drivers.license_no.ilike(f"%{search_text}%"))
            )
            query = query.where(search_conditions)
        
        # Get total count using the same search conditions
        count_query = select(func.count()).select_from(Drivers)
        if active is not None:
            count_query = count_query.where(Drivers.is_active == active)
        if search_conditions is not None:
            count_query = count_query.where(search_conditions)
        
        total_result = await db.execute(count_query)
        total_count = total_result.scalar()
        
        offset = skip * limit
        
        # Apply pagination and ordering
        query = query.order_by(Drivers.created_at.desc()).offset(offset).limit(limit)
        
        result = await db.execute(query)
        drivers = result.scalars().all()
        
        # Convert ORM objects to Pydantic models with customer details
        drivers_data = []
        for driver in drivers:
            driver_dict = DriverOut.model_validate(driver).model_dump()
            if driver.customer:
                driver_dict['customer_code'] = driver.customer.customer_code
                driver_dict['customer_name'] = driver.customer.name
            drivers_data.append(DriverOut(**driver_dict))
        
        # Build dynamic message based on applied filters
        dynamic_msg = _build_filter_message(
            DRIVER_LIST_FETCHED,
            search=search_text,
            active=active
        )
        
        list_data = DriverListData(
            drivers=drivers_data,
            total=total_count,
            skip=skip,
            limit=limit,
            msg=dynamic_msg
        )
        
        return list_data
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to fetch drivers list",
            status_code=500,
            details=f"Failed to fetch drivers list: {str(e)}",
            msg=f"{DRIVER_LIST_FETCHED} but failed to fetch drivers list: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def update_drivers(request, driver_id: int, driver_data: DriverIn, db):
    """
    Update an existing driver
    """
    try:
        # Find driver
        result = await db.execute(
            select(Drivers).where(Drivers.id == driver_id)
        )
        driver = result.scalar_one_or_none()
        
        if not driver:
            raise NotFoundAPIError(
                message=f"Driver with id {driver_id} not found",
                msg=DRIVER_NOT_FOUND()
            )
        
        # Check if driver code is being updated and if it already exists
        if driver_data.driver_code and driver_data.driver_code != driver.driver_code:
            code_check = await db.execute(
                select(Drivers).where(Drivers.driver_code == driver_data.driver_code)
            )
            existing_code = code_check.scalar_one_or_none()
            if existing_code:
                raise BadRequestAPIError(
                    message="Driver with this code already exists",
                    msg=f"{CLICKED_EDIT_DRIVER} but another driver with code '{driver_data.driver_code}' already exists"
                )
        
        # Check if license number is being updated and if it already exists
        if driver_data.license_no and driver_data.license_no != driver.license_no:
            license_check = await db.execute(
                select(Drivers).where(Drivers.license_no == driver_data.license_no)
            )
            existing_license = license_check.scalar_one_or_none()
            if existing_license:
                raise BadRequestAPIError(
                    message="Driver with this license number already exists",
                    msg=f"{CLICKED_EDIT_DRIVER} but another driver with license number '{driver_data.license_no}' already exists"
                )
        
        # Audit: UPDATE - capture before state
        user = request.state.user
        tenant_id = int(user.get('tenant_id'))
        before_dict = serialize_model(driver)
        
        # Get update data using schema method
        update_data = driver_data.update_existing()
        
        # Update the driver attributes
        for key, value in update_data.items():
            setattr(driver, key, value)
        
        await db.commit()
        await db.refresh(driver)
        
        # Audit: UPDATE - capture after state and log
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(driver)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")),
                username=user.get("username"),
                entity_name="Drivers",
                entity_pk=str(driver_id),
                operation="UPDATE",
                before_json=before_dict,
                after_json=after_dict,
                changed_keys=changed_keys,
                reason=request.headers.get('X-Change-Reason'),
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        # Convert ORM object to Pydantic model
        driver_dict = DriverOut.model_validate(driver).model_dump()
        if driver.customer_id:
            customer_result = await db.execute(
                select(Customers).where(Customers.id == driver.customer_id)
            )
            customer = customer_result.scalar_one_or_none()
            if customer:
                driver_dict['customer_code'] = customer.customer_code
                driver_dict['customer_name'] = customer.name
        driver_out = DriverOut(**driver_dict)
        return {
            "msg": DRIVER_UPDATED(driver_name=driver.name),
            "data": driver_out
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to update driver",
            status_code=500,
            details=f"Failed to update driver: {str(e)}",
            msg=f"{CLICKED_EDIT_DRIVER} but failed to update driver: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def delete_drivers(request, driver_id: int, db):
    """
    Delete a driver by ID (hard delete)
    """
    try:
        # Find driver
        result = await db.execute(
            select(Drivers).where(Drivers.id == driver_id)
        )
        driver = result.scalar_one_or_none()
        
        if not driver:
            raise NotFoundAPIError(
                message=f"Driver with id {driver_id} not found",
                msg=DRIVER_NOT_FOUND()
            )
        
        driver_name = driver.name

        # Prevent delete if driver is used in process details
        in_use_result = await db.execute(
            select(func.count()).select_from(ProcessDetail).where(ProcessDetail.driver_id == driver_id)
        )
        in_use_count = in_use_result.scalar_one()
        if in_use_count and int(in_use_count) > 0:
            raise BadRequestAPIError(
                message="Driver is in use and cannot be deleted",
                msg=f"{CLICKED_DELETE_DRIVER} but cannot delete driver '{driver_name}' because it is used in process details",
                details={"driver_id": driver_id, "driver_name": driver_name}
            )
        
        # BEFORE for audit
        before_dict = serialize_model(driver)
        
        # Hard delete the driver
        await db.delete(driver)
        await db.commit()
        
        # Audit: DELETE
        try:
            actor = getattr(request.state, 'user', {}) or {}
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=int(actor.get('tenant_id')) if actor.get('tenant_id') else None,
                user_id=int(actor.get("sub")) if actor.get("sub") else None,
                username=actor.get("username"),
                entity_name="Drivers",
                entity_pk=str(driver_id),
                operation="DELETE",
                before_json=before_dict,
                after_json=None,
                changed_keys=list(before_dict.keys()) if before_dict else None,
                reason=request.headers.get('X-Change-Reason'),
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        return {
            "message": f"Driver deleted successfully",
            "msg": DRIVER_DELETED(driver_name=driver_name)
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to delete driver",
            status_code=500,
            details=f"Failed to delete driver: {str(e)}",
            msg=f"{CLICKED_DELETE_DRIVER} but failed to delete driver: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
