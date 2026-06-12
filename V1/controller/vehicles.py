from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select,func,or_
from sqlalchemy.orm import selectinload
import re

def normalize_vehicle_number(vehicle_no):
    """Normalize vehicle number for search by removing spaces and converting to uppercase"""
    if not vehicle_no:
        return ""
    return vehicle_no.replace(" ", "").upper()

def format_vehicle_number(vehicle_no):
    """Format vehicle number to add spaces if not present, keep existing format if already spaced"""
    if not vehicle_no:
        return ""
    
    # Remove spaces and convert to uppercase for processing
    clean_no = vehicle_no.replace(" ", "").upper()
    
    # If original already has proper spacing, return as is
    if " " in vehicle_no and len(vehicle_no.split()) >= 3:
        return vehicle_no.upper()
    
    # Format: AS 02 DA 3411 (state code 2, district code 2, series 2, number 4)
    if len(clean_no) == 10:
        return f"{clean_no[:2]} {clean_no[2:4]} {clean_no[4:6]} {clean_no[6:]}"
    # Format: GJ 05 AB 1234 (state code 2, district code 2, series 2, number 4)
    elif len(clean_no) == 10:
        return f"{clean_no[:2]} {clean_no[2:4]} {clean_no[4:6]} {clean_no[6:]}"
    # Format: GJ05AB1234 (no spaces)
    elif len(clean_no) == 10:
        return f"{clean_no[:2]} {clean_no[2:4]} {clean_no[4:6]} {clean_no[6:]}"
    # If length doesn't match expected patterns, return cleaned version
    else:
        return clean_no

from V1.modules.models.vehicles import Vehicles
from V1.modules.models.customers import Customers
from V1.modules.models.process import ProcessDetail, ProcessWeight, ProcessAttachment
from V1.modules.schemas.vehicles import VehicleOut,VehicleIn,VehicleListOut
import io
import traceback
import re
from datetime import datetime, timezone

import json
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import (
    VEHICLE_CREATED, VEHICLE_UPDATED, VEHICLE_DELETED,
    VEHICLE_FETCHED, VEHICLE_LIST_FETCHED, VEHICLE_NOT_FOUND,
    VEHICLE_ALREADY_EXISTS,
    CLICKED_ADD_VEHICLE, CLICKED_EDIT_VEHICLE, CLICKED_DELETE_VEHICLE
)


def parse_last_tare_date(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        raw = value.strip()
        if raw.endswith('Z'):
            raw = raw[:-1] + '+00:00'

        candidates = [
            '%Y-%m-%d',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M:%S.%f',
        ]
        for fmt in candidates:
            try:
                dt = datetime.strptime(raw, fmt)
                if fmt == '%Y-%m-%d':
                    return dt.replace(hour=0, minute=0, second=0, microsecond=0)
                return dt
            except Exception:
                continue

        try:
            return datetime.fromisoformat(raw)
        except Exception:
            return None

    return None

async def get_vehicle_by_id(request,vehicle_id, db):
    """Get a vehicle by ID"""
    try: 
        result = await db.execute(select(Vehicles).where(Vehicles.id == vehicle_id))
        vehicle = result.scalar_one_or_none()
        if not vehicle:
            raise NotFoundAPIError(
                message=f"Vehicle with id {vehicle_id} not found",
                msg=VEHICLE_NOT_FOUND()
            )
        vehicle.customer_name = None
        # Convert ORM model to Pydantic schema
        vehicle_out = VehicleOut.model_validate(vehicle)
        vehicle_out.msg = VEHICLE_FETCHED(vehicle_no=vehicle_out.vehicle_no)
        return vehicle_out
    
    except Exception as e:
        traceback.print_exc()
       
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
                message=f"Failed to fetch vehicle data: {str(e)}",
                status_code=500,
                msg=f"{VEHICLE_FETCHED()} but failed to fetch vehicle data: {str(e)}",
                error_code="INTERNAL_SERVER_ERROR"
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
    
    # Add active filter
    if filters.get('active') is not None:
        filter_parts.append(f"active={filters['active']}")
    
    # Build final message
    if filter_parts:
        return f"{base_msg} with filters: {', '.join(filter_parts)}"
    return base_msg

async def get_vehicles(request,db,skip,limit,sort_by,ascending,search_text,active=None):
    try:
        # Calculate offset from skip value
        offset = skip * limit
        
        # Start building the query
        query = select(Vehicles)

        if active is not None:
            query = query.where(Vehicles.is_active == active)
        
        # Add search filter if provided
        if search_text:
            # Normalize search text for better matching
            normalized_search = normalize_vehicle_number(search_text)
            query = query.where(or_(
                func.replace(func.upper(Vehicles.vehicle_no), " ", "").ilike(f"%{normalized_search}%"),
                Vehicles.vehicle_no.ilike(f"%{search_text}%"),
                Vehicles.vehicle_type.ilike(f"%{search_text}%"),
            ))
            
        # Add sorting
        if sort_by:
            sort_column = getattr(Vehicles, sort_by.value)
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
        vehicles = result.scalars().all()
        
        vehicle_outs = []
        for vehicle in vehicles:
            vehicle.customer_name = None
            vehicle_outs.append(VehicleOut.model_validate(vehicle))

        response =  VehicleListOut(
            vehicles=vehicle_outs,
            total=total_count,
            skip=skip,
            limit=limit,
            sort_by=sort_by,
            ascending=ascending,
            msg=_build_filter_message(
                VEHICLE_LIST_FETCHED,
                search=search_text,
                sort_by=sort_by.value if sort_by else None,
                ascending=ascending,
                active=active
            )
        )

        return response
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
                message=f"Failed to fetch vehicles list: {str(e)}",
                status_code=500,
                msg=f"{VEHICLE_LIST_FETCHED} but failed to fetch vehicles list: {str(e)}",
                error_code="INTERNAL_SERVER_ERROR"
            )

async def create_vehicle(request,vehicle_data: VehicleIn, db):
    try:
        user = request.state.user
        user_id = int(user.get("sub"))
        tenant_id = int(user.get("tenant_id"))
        existing_vehicle = await db.execute(select(Vehicles).where(Vehicles.vehicle_no == vehicle_data.vehicle_no))
        if existing_vehicle.scalar_one_or_none():
            raise BadRequestAPIError(
                message="Vehicle with this vehicle number already exists",
                msg=VEHICLE_ALREADY_EXISTS(vehicle_no=vehicle_data.vehicle_no),
                error_code="VEHICLE_EXISTS"
            )
        # Create ORM object from VehicleIn data
        # Preserve schema to extract notes for audit reason
        
        vehicle_data = vehicle_data.create_new()
        if vehicle_data.get('last_tare_date') is not None:
            vehicle_data['last_tare_date'] = parse_last_tare_date(vehicle_data.get('last_tare_date'))
        new_vehicle = Vehicles(**vehicle_data)
        # new_vehicle.created_by = user_id
        # new_vehicle.updated_by = user_id
        new_vehicle.tenant_id = tenant_id

        # Add and commit
        db.add(new_vehicle)
        await db.commit()
        await db.refresh(new_vehicle)  # Refresh to get generated fields like ID

        # Audit: CREATE
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_vehicle)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=user_id,
                username=user.get("username"),
                entity_name="Vehicles",
                entity_pk=str(new_vehicle.id),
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

        # Convert ORM model to Pydantic schema
        vehicle_out = await get_vehicle_by_id(request,new_vehicle.id, db)
        return {"msg": VEHICLE_CREATED(vehicle_no=new_vehicle.vehicle_no), "data": vehicle_out}
    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message=f"Failed to create vehicle",
            status_code=500,
            msg=f"{CLICKED_ADD_VEHICLE} but failed to create vehicle: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR",
            details={
                f"Failed to create vehicle: {str(e)}"
            }
        )
        
async def update_vehicle(request,id: int, vehicle_data: VehicleIn, db):
    try:
        user = request.state.user
        user_id = int(user.get("sub"))
        existing_vehicle = await db.execute(select(Vehicles).where(Vehicles.id == id))
        vehicle = existing_vehicle.scalar_one_or_none()
        if not vehicle:
            raise NotFoundAPIError(
                message=f"Vehicle with id {id} not found",
                msg=VEHICLE_NOT_FOUND(),
                error_code="VEHICLE_NOT_FOUND"
            )
        
        # Audit: UPDATE - capture before state
        before_dict = serialize_model(vehicle)

        # Get update data
        update_data = vehicle_data.update_existing()
        if 'last_tare_date' in update_data and update_data.get('last_tare_date') is not None:
            update_data['last_tare_date'] = parse_last_tare_date(update_data.get('last_tare_date'))
        
        # Update the device attributes
        for key, value in update_data.items():
            setattr(vehicle, key, value)
     
            
        await db.commit()
        await db.refresh(vehicle)

        # Audit: UPDATE - capture after state and log
        try:
            user = request.state.user
            tenant_id = int(user.get("tenant_id"))
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(vehicle)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=user_id,
                username=user.get("username"),
                entity_name="Vehicles",
                entity_pk=str(id),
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
        
        # Convert ORM model to Pydantic schema
        vehicle_out = await get_vehicle_by_id(request,vehicle.id, db)
        return {"msg": VEHICLE_UPDATED(vehicle_no=vehicle.vehicle_no), "data": vehicle_out}
    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message=f"Failed to update vehicle: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_EDIT_VEHICLE} but failed to update vehicle: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def delete_vehicle(request,id: int, db):
    try:
        existing_vehicle = await db.execute(select(Vehicles).where(Vehicles.id == id))
        vehicle = existing_vehicle.scalar_one_or_none()
        if not vehicle:
            raise NotFoundAPIError(
                message=f"Vehicle with id {id} not found",
                msg=VEHICLE_NOT_FOUND(),
                error_code="VEHICLE_NOT_FOUND"
            )

        vehicle_no = vehicle.vehicle_no
        
        # Prevent delete if vehicle is used in process details
        in_use_result = await db.execute(
            select(func.count()).select_from(ProcessDetail).where(ProcessDetail.vehicle_id == id)
        )
        in_use_count = in_use_result.scalar_one()
        if in_use_count and int(in_use_count) > 0:
            raise BadRequestAPIError(
                message="Vehicle is in use and cannot be deleted",
                msg=f"{CLICKED_DELETE_VEHICLE} but cannot delete vehicle '{vehicle_no}' because it is used in process details",
                details={"vehicle_id": id, "vehicle_no": vehicle_no}
            )
        
        # BEFORE for audit
        before_dict = serialize_model(vehicle)

        # Delete the vehicle
        await db.delete(vehicle)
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
                entity_name="Vehicles",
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

        return {"message": "Vehicle deleted successfully", "msg": VEHICLE_DELETED(vehicle_no=vehicle_no)}
    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message=f"Failed to delete vehicle: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_DELETE_VEHICLE} but failed to delete vehicle: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
        