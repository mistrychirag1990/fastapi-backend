from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select, func, or_
from V1.modules.models.cctv_settings import CCTVSettings
from V1.modules.schemas.cctv_settings import CCTVSettingsOut, CCTVSettingsIn, CCTVSettingsListOut, CCTVSettingsSortField
import io
import traceback
import re
import os
from pathlib import Path
from datetime import datetime, timezone
import json
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import (
    CCTV_SETTINGS_CREATED, CCTV_SETTINGS_UPDATED, CCTV_SETTINGS_DELETED,
    CCTV_SETTINGS_FETCHED, CCTV_SETTINGS_LIST_FETCHED, CCTV_SETTINGS_NOT_FOUND,
    CLICKED_ADD_CCTV_SETTINGS, CLICKED_EDIT_CCTV_SETTINGS, CLICKED_DELETE_CCTV_SETTINGS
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

def _normalize_path(path: str) -> str:
    """Normalize path to work cross-platform (Windows/Linux)"""
    if not path:
        return path
    
    # Convert to Path object for cross-platform handling
    path_obj = Path(path)
    
    # Convert back to string with forward slashes for consistency
    # This ensures paths work in both Windows and Linux
    return str(path_obj).replace('\\', '/')

async def get_cctv_settings_by_id(request, cctv_settings_id, db):
    """Get CCTV settings by ID"""
    try:
        result = await db.execute(select(CCTVSettings).where(CCTVSettings.id == cctv_settings_id))
        cctv_settings = result.scalar_one_or_none()
        if not cctv_settings:
            raise NotFoundAPIError(
                message=f"CCTV Settings with id {cctv_settings_id} not found",
                msg=CCTV_SETTINGS_NOT_FOUND()
            )

        # Convert ORM model to Pydantic schema
        cctv_settings_out = CCTVSettingsOut.model_validate(cctv_settings)
        cctv_settings_out.msg = CCTV_SETTINGS_FETCHED(camera_name=cctv_settings.name or f"ID-{cctv_settings.id}")
        return cctv_settings_out
    except Exception as e:
        if isinstance(e, APIError):
            raise
        raise APIError(message=str(e), msg="Failed to fetch CCTV settings")

async def get_cctv_settings_list(request, db, skip=0, limit=10, sort_by=CCTVSettingsSortField.UPDATED_AT, ascending=False, search_text=None):
    """Get list of CCTV settings with pagination, sorting, and search"""
    try:
        # Build base query
        query = select(CCTVSettings)
        
        # Apply search filter if provided
        if search_text:
            search_filter = or_(
                CCTVSettings.name.ilike(f"%{search_text}%"),
                CCTVSettings.ip.ilike(f"%{search_text}%"),
                CCTVSettings.stream.ilike(f"%{search_text}%")
            )
            # For channel (integer field), try to convert search_text to int for exact match
            try:
                search_int = int(search_text)
                search_filter = or_(search_filter, CCTVSettings.channel == search_int)
            except ValueError:
                # If search_text is not a number, don't include channel in search
                pass
            query = query.where(search_filter)
        
        # Apply sorting
        sort_column = getattr(CCTVSettings, sort_by.value, CCTVSettings.updated_at)
        if ascending:
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination
        query = query.offset(skip).limit(limit)
        
        # Execute query
        result = await db.execute(query)
        cctv_settings_list = result.scalars().all()
        
        # Convert to Pydantic schemas
        cctv_settings_out = [CCTVSettingsOut.model_validate(settings) for settings in cctv_settings_list]
        
        # Build message with filters
        filters = {
            'search': search_text,
            'sort_by': sort_by.value,
            'ascending': ascending
        }
        message = _build_filter_message(CCTV_SETTINGS_LIST_FETCHED, **filters)
        
        return CCTVSettingsListOut(
            cctv_settings=cctv_settings_out,
            total=total,
            skip=skip,
            limit=limit,
            sort_by=sort_by,
            ascending=ascending,
            msg=message
        )
    except Exception as e:
        if isinstance(e, APIError):
            raise
        raise APIError(message=str(e), msg="Failed to fetch CCTV settings list")

async def create_cctv_settings(request, cctv_settings_data: CCTVSettingsIn, db):
    """Create new CCTV settings"""
    try:
        # Get tenant_id from request (assuming it's available in request.state)
        user = request.state.user
        tenant_id = int(user.get("tenant_id"))
        
        if not tenant_id:
            raise BadRequestAPIError(message="Tenant ID is required", msg="Tenant information not found")
        
        # Check if CCTV settings with same IP and port already exist for this tenant
        existing_query = select(CCTVSettings).where(
            CCTVSettings.tenant_id == tenant_id,
            CCTVSettings.ip == cctv_settings_data.ip,
            CCTVSettings.port == cctv_settings_data.port
        )
        existing_result = await db.execute(existing_query)
        existing_settings = existing_result.scalar_one_or_none()
        
        if existing_settings:
            raise BadRequestAPIError(
                message="CCTV settings with this IP and port already exist",
                msg=f"CCTV settings for IP {cctv_settings_data.ip}:{cctv_settings_data.port} already exist"
            )
        
        # Normalize path if provided
        if cctv_settings_data.path:
            cctv_settings_data.path = _normalize_path(cctv_settings_data.path)
        
        # Create new CCTV settings
        new_settings_data = cctv_settings_data.create_new()
        new_settings_data['tenant_id'] = tenant_id
        
        new_cctv_settings = CCTVSettings(**new_settings_data)
        db.add(new_cctv_settings)
        await db.commit()
        await db.refresh(new_cctv_settings)
        
        # Audit: CREATE
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_cctv_settings)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")),
                username=user.get("username"),
                entity_name="cctv_settings",
                entity_pk=str(new_cctv_settings.id),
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
        
        # Convert to output schema
        cctv_settings_out = await get_cctv_settings_by_id(request, cctv_settings_id=new_cctv_settings.id, db=db)
        cctv_settings_out.msg = CCTV_SETTINGS_CREATED(camera_name=new_cctv_settings.name or f"ID-{new_cctv_settings.id}")
        
        return cctv_settings_out
    except Exception as e:
        await db.rollback()
        if isinstance(e, APIError):
            raise
        raise APIError(message=str(e), msg="Failed to create CCTV settings")

async def update_cctv_settings(request, cctv_settings_id: int, cctv_settings_data: CCTVSettingsIn, db):
    """Update existing CCTV settings"""
    try:
        
         # Get tenant_id from request (assuming it's available in request.state)
        user = request.state.user
        tenant_id = int(user.get("tenant_id"))
        
        
        # Get existing CCTV settings
        result = await db.execute(select(CCTVSettings).where(CCTVSettings.id == cctv_settings_id, CCTVSettings.tenant_id == tenant_id))
        existing_settings = result.scalar_one_or_none()
        
        if not existing_settings:
            raise NotFoundAPIError(
                message=f"CCTV Settings with id {cctv_settings_id} not found",
                msg=CCTV_SETTINGS_NOT_FOUND()
            )
        
        # Check if settings belong to the tenant
        if existing_settings.tenant_id != tenant_id:
            raise UnauthorizedAPIError(
                message="You don't have permission to update these CCTV settings",
                msg="Access denied"
            )
        
        # Check for duplicate IP and port (excluding current record)
        if cctv_settings_data.ip and cctv_settings_data.port:
            duplicate_query = select(CCTVSettings).where(
                CCTVSettings.tenant_id == tenant_id,
                CCTVSettings.ip == cctv_settings_data.ip,
                CCTVSettings.port == cctv_settings_data.port,
                CCTVSettings.id != cctv_settings_id
            )
            duplicate_result = await db.execute(duplicate_query)
            duplicate_settings = duplicate_result.scalar_one_or_none()
            
            if duplicate_settings:
                raise BadRequestAPIError(
                    message="CCTV settings with this IP and port already exist",
                    msg=f"CCTV settings for IP {cctv_settings_data.ip}:{cctv_settings_data.port} already exist"
                )
        
        # Store old values for audit
        before_dict = serialize_model(existing_settings)
        
        
        # Normalize path if provided
        if cctv_settings_data.path:
            cctv_settings_data.path = _normalize_path(cctv_settings_data.path)
        
        # Update settings
        update_data = cctv_settings_data.update_existing()
        for field, value in update_data.items():
            setattr(existing_settings, field, value)
        
        await db.commit()
        await db.refresh(existing_settings)
       
         # Audit: UPDATE - capture after state and log
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(existing_settings)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")),
                username=user.get("username"),
                entity_name="cctv_settings",
                entity_pk=str(existing_settings.id),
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
        
        
        # Convert to output schema
        cctv_settings_out = await get_cctv_settings_by_id(request, cctv_settings_id=existing_settings.id, db=db)
        cctv_settings_out.msg = CCTV_SETTINGS_UPDATED(camera_name=existing_settings.name or f"ID-{existing_settings.id}")
        
        return cctv_settings_out
    except Exception as e:
        await db.rollback()
        if isinstance(e, APIError):
            raise
        raise APIError(message=str(e), msg="Failed to update CCTV settings")

async def delete_cctv_settings(request, cctv_settings_id: int, db):
    """Delete CCTV settings"""
    try:
         # Get tenant_id from request (assuming it's available in request.state)
        user = request.state.user
        tenant_id = int(user.get("tenant_id"))
        
        # Get existing CCTV settings
        result = await db.execute(select(CCTVSettings).where(CCTVSettings.id == cctv_settings_id, CCTVSettings.tenant_id == tenant_id))
        existing_settings = result.scalar_one_or_none()
        
        if not existing_settings:
            raise NotFoundAPIError(
                message=f"CCTV Settings with id {cctv_settings_id} not found",
                msg=CCTV_SETTINGS_NOT_FOUND()
            )

        
        # Check if settings belong to the tenant
        if existing_settings.tenant_id != tenant_id:
            raise UnauthorizedAPIError(
                message="You don't have permission to delete these CCTV settings",
                msg="Access denied"
            )
        
        # Store old values for audit
        old_values = serialize_model(existing_settings)
        camera_name = existing_settings.name or f"ID-{existing_settings.id}"
        
         # BEFORE for audit
        before_dict = serialize_model(existing_settings)
        
        # Delete settings
        await db.delete(existing_settings)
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
                entity_name="cctv_settings",
                entity_pk=str(existing_settings.id),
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
            "msg": CCTV_SETTINGS_DELETED(camera_name=camera_name),
            "id": cctv_settings_id
        }
    except Exception as e:
        await db.rollback()
        if isinstance(e, APIError):
            raise
        raise APIError(message=str(e), msg="Failed to delete CCTV settings")