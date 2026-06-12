from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select, func, or_
from V1.modules.models.device import Device
from V1.modules.schemas.devices import DeviceOut, DeviceIn, DeviceListOut
import io
import traceback
import re
from datetime import datetime, timezone
import json
from V1.utils.audit import log_change, serialize_model
from V1.modules.models.process import ProcessWeight
from V1.constant.message import (
    DEVICE_CREATED, DEVICE_UPDATED, DEVICE_DELETED,
    DEVICE_FETCHED, DEVICE_LIST_FETCHED, DEVICE_NOT_FOUND,
    CLICKED_ADD_DEVICE, CLICKED_EDIT_DEVICE, CLICKED_DELETE_DEVICE
)

def _build_filter_message(base_msg: str, **filters) -> str:
    """Build dynamic message based on applied filters"""
    filter_parts = []
    
    # Add search filter
    if filters.get('search'):
        filter_parts.append(f"search='{filters['search']}'")
    
    # Add sorting info
    if filters.get('sort_by'):
        direction = 'ascending' if filters.get('ascending') else 'descending'
        filter_parts.append(f"sorted by {filters['sort_by']} ({direction})")
    
    # Build final message
    if filter_parts:
        return f"{base_msg} with filters: {', '.join(filter_parts)}"
    return base_msg

async def get_device_by_id(request, device_id, db):
    """Get a device by ID"""
    try:
        result = await db.execute(select(Device).where(Device.id == device_id))
        device = result.scalar_one_or_none()
        if not device:
            raise NotFoundAPIError(
                message=f"Device with id {device_id} not found",
                msg=DEVICE_NOT_FOUND()
            )

        # Convert ORM model to Pydantic schema
        device_out = DeviceOut.model_validate(device)
        device_out.msg = DEVICE_FETCHED(device_name=device.balance_id)
        return device_out
    
    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=f"Failed to fetch device data: {str(e)}",
            msg=f"{DEVICE_FETCHED()} but failed to fetch device data: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def get_devices(request, db, skip, limit, sort_by, ascending, search_text):
    try:
        # Calculate offset from skip value
        offset = skip * limit
        
        # Start building the query
        query = select(Device)
        
        # Add search filter if provided
        if search_text:
            query = query.where(or_(
               
                Device.make.ilike(f"%{search_text}%"),
                Device.model_no.ilike(f"%{search_text}%"),
                Device.balance_id.ilike(f"%{search_text}%"),
                Device.machine_no.ilike(f"%{search_text}%"),
                Device.unit.ilike(f"%{search_text}%"),
                Device.area.ilike(f"%{search_text}%"),
                Device.ip_address.ilike(f"%{search_text}%"),
                Device.notes.ilike(f"%{search_text}%")
            ))
            
        # Add sorting
        if sort_by:
            sort_column = getattr(Device, sort_by.value)
            if ascending:
                query = query.order_by(sort_column.asc())
            else:
                query = query.order_by(sort_column.desc())
                
        # Get total count (before pagination)
        count_query = select(func.count()).select_from(query.subquery())
        result_count = await db.execute(count_query)
        total_count = result_count.scalar_one()
        # Add pagination
        query = query.offset(offset).limit(limit)
            
        # Execute the query
        result = await db.execute(query)
        devices = result.scalars().all()
        
        # Convert ORM models to Pydantic schemas
        device_outs = [DeviceOut.model_validate(device) for device in devices]
        
        # Build dynamic message based on applied filters
        dynamic_msg = _build_filter_message(
            DEVICE_LIST_FETCHED,
            search=search_text,
            sort_by=sort_by.value if sort_by else None,
            ascending=ascending
        )
        
        response = DeviceListOut(
            devices=device_outs,
            total=total_count,
            skip=skip,
            limit=limit,
            sort_by=sort_by,
            ascending=ascending,
            msg=dynamic_msg
        )
        
        return response
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=f"Failed to fetch devices list: {str(e)}",
            msg=f"{DEVICE_LIST_FETCHED} but failed to fetch devices list: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )

async def create_device(request, device_data: DeviceIn, db):
    try:
        user = request.state.user
        user_id = int(user.get("sub"))
        tenant_id = int(user.get("tenant_id"))
        existing_device = await db.execute(select(Device).where(Device.balance_id == device_data.balance_id))
        if existing_device.scalar_one_or_none():
            raise BadRequestAPIError(
                message="Device with this balance ID already exists",
                msg=f"{CLICKED_ADD_DEVICE} but device with balance ID '{device_data.balance_id}' already exists"
            )
        # Create ORM object from DeviceIn data
        # Preserve schema to extract notes for audit reason
        device_notes = device_data.notes
        device_data = device_data.create_new()
        new_device = Device(**device_data)
        new_device.created_by = user_id
        new_device.updated_by = user_id
        new_device.tenant_id = tenant_id

        # Add and commit
        db.add(new_device)
        await db.commit()
        await db.refresh(new_device)  # Refresh to get generated fields like ID

        # Audit: CREATE
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_device)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=user_id,
                username=user.get("username"),
                entity_name="Device",
                entity_pk=str(new_device.id),
                operation="CREATE",
                before_json=None,
                after_json=after_dict,
                changed_keys=list(after_dict.keys()) if after_dict else None,
                reason=request.headers.get('X-Change-Reason') or device_notes,
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass

        # Convert ORM model to Pydantic schema
        device_out = DeviceOut.model_validate(new_device)
        return {
            "msg": DEVICE_CREATED(device_name=new_device.balance_id),
            "data": device_out
        }
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=f"Failed to create device: {str(e)}",
            msg=f"{CLICKED_ADD_DEVICE} but failed to create device: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def update_device(request, id: int, device_data: DeviceIn, db):
    try:
        user = request.state.user
        user_id = int(user.get("sub"))
        existing_device = await db.execute(select(Device).where(Device.id == id))
        device = existing_device.scalar_one_or_none()
        if not device:
            raise NotFoundAPIError(
                message=f"Device with id {id} not found",
                msg=DEVICE_NOT_FOUND()
            )
        
        # Audit: UPDATE - capture before state
        before_dict = serialize_model(device)
        device_notes = device_data.notes

        # Get update data
        update_data = device_data.update_existing()
        update_data["updated_by"] = user_id
        
        # Update the device attributes
        for key, value in update_data.items():
            setattr(device, key, value)
     
            
        await db.commit()
        await db.refresh(device)

        # Audit: UPDATE - capture after state and log
        try:
            user = request.state.user
            tenant_id = int(user.get("tenant_id"))
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(device)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=user_id,
                username=user.get("username"),
                entity_name="Device",
                entity_pk=str(id),
                operation="UPDATE",
                before_json=before_dict,
                after_json=after_dict,
                changed_keys=changed_keys,
                reason=request.headers.get('X-Change-Reason') or device_notes,
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        # Convert ORM model to Pydantic schema
        device_out = DeviceOut.model_validate(device)
        return {
            "msg": DEVICE_UPDATED(device_name=device.balance_id),
            "data": device_out
        }
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=f"Failed to update device: {str(e)}",
            msg=f"{CLICKED_EDIT_DEVICE} but failed to update device: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def delete_device(request, id: int, db):
    try:
        existing_device = await db.execute(select(Device).where(Device.id == id))
        device = existing_device.scalar_one_or_none()
        if not device:
            raise NotFoundAPIError(
                message=f"Device with id {id} not found",
                msg=DEVICE_NOT_FOUND()
            )
        
        device_name = device.balance_id

        # Prevent delete if device is used in process weights
        in_use_result = await db.execute(
            select(func.count()).select_from(ProcessWeight).where(ProcessWeight.device_id == id)
        )
        in_use_count = in_use_result.scalar_one()
        if in_use_count and int(in_use_count) > 0:
            raise BadRequestAPIError(
                message="Device is in use and cannot be deleted",
                msg=f"{CLICKED_DELETE_DEVICE} but cannot delete device '{device_name}' because it is used in process weights",
                details={"device_id": id, "balance_id": device_name}
            )
        
        # BEFORE for audit
        before_dict = serialize_model(device)

        # Delete the device
        await db.delete(device)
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
                entity_name="Device",
                entity_pk=str(id),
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
            "message": f"Device deleted successfully",
            "msg": DEVICE_DELETED(device_name=device_name)
        }
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=f"Failed to delete device: {str(e)}",
            msg=f"{CLICKED_DELETE_DEVICE} but failed to delete device: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
        