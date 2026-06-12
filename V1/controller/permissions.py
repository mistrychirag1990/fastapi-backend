from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError
from sqlalchemy import select,func,or_
from V1.modules.models.tenants_and_user import Permission as Permissions
from V1.modules.schemas.tenants_and_users import PermissionsOut,PermissionsIn,PermissionsListOut
import io
import traceback
import re
from datetime import datetime, timezone
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import get_success_message, get_list_fetched_message


async def get_permission_by_id(request,permission_id, db):
    """Get a device by ID"""
    try: 
        
        result = await db.execute(select(Permissions).where(Permissions.id == permission_id))
        permission = result.scalar_one_or_none()
        if not permission:
            raise NotFoundAPIError(f"Permission with id {permission_id} not found")

        # Convert ORM model to Pydantic schema
        permission_out = PermissionsOut.model_validate(permission)
        return permission_out
    
    except Exception as e:
       
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message = "INTERNAL_SERVER_ERROR",
            details=f"Failed to fetch sample data: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def get_permissions(request,db,sort_by,ascending,search_text):
    try:
        # Calculate offset from skip value
        # offset = skip * limit
        
        # Start building the query
        query = select(Permissions)
        
        # Add search filter if provided
            
        if search_text:
            query = query.where(Permissions.code.ilike(f"%{search_text}%"))
            
        # Add sorting
        if sort_by:
            sort_column = getattr(Permissions, sort_by.value)
            if ascending:
                query = query.order_by(sort_column.asc())
            else:
                query = query.order_by(sort_column.desc())
                
        # Get total count (before pagination)
        count_query = select(func.count()).select_from(query.subquery())
        result_count = await db.execute(count_query)
        total_count = result_count.scalar_one()
        # Add pagination
        # query = query.offset(offset).limit(limit)
            
        # Execute the query
        result = await db.execute(query)
        permissions = result.scalars().all()
        
        # Convert ORM models to Pydantic schemas
        permission_outs = [PermissionsOut.model_validate(permission) for permission in permissions]
        response =  PermissionsListOut(
            permissions=permission_outs,
            total=total_count,
            # skip=skip,
            # limit=limit,
            sort_by=sort_by,
            ascending=ascending
        )
        
        # Convert ORM models to Pydantic schemas
        return response
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message = "INTERNAL_SERVER_ERROR",
            details=f"Failed to fetch sample data: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR"
        )

               
async def create_permission(request,permission_data: PermissionsIn, db):
    try:
        permission_code = str(permission_data.code).strip()
        existing_permission = await db.execute(
                    select(Permissions).where(
                        func.lower(func.trim(Permissions.code)) == permission_code.lower()
                    )
                )
        if existing_permission.scalar_one_or_none():
            raise BadRequestAPIError(
                message="Permission with this code already exists"
            )
        # Create ORM object from DeviceIn data
        # Preserve schema to extract description for audit reason
        permission_description = permission_data.description
        permission_data = permission_data.create_new()
        new_permission = Permissions(**permission_data)

        # Add and commit
        db.add(new_permission)
        await db.commit()
        await db.refresh(new_permission)  # Refresh to get generated fields like ID
        
        # Audit: CREATE
        try:
            user = request.state.user
            tenant_id = int(user.get('tenant_id')) if user.get('tenant_id') else None
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_permission)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")) if user.get("sub") else None,
                username=user.get("username"),
                entity_name="Permissions",
                entity_pk=str(new_permission.id),
                operation="CREATE",
                before_json=None,
                after_json=after_dict,
                changed_keys=list(after_dict.keys()) if after_dict else None,
                reason=request.headers.get('X-Change-Reason') or permission_description,
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass

        # Convert ORM model to Pydantic schema
        permission_out = await get_permission_by_id(request,new_permission.id, db)
        return {"msg": "Permission created successfully", "data": permission_out}
    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message = "INTERNAL_SERVER_ERROR",
            details=f"Failed to create permission: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def update_permission(request,id: int, permission_data: PermissionsIn, db):
    try:
        existing_permission = await db.execute(select(Permissions).where(Permissions.id == id))
        permission = existing_permission.scalar_one_or_none()
        if not permission:
            raise NotFoundAPIError(f"Permission with id {id} not found")
        
        # Audit: UPDATE - capture before state
        before_dict = serialize_model(permission)
        permission_description = permission_data.description

        # Get update data
        update_data = permission_data.update_existing()
        
        # Update the device attributes
        for key, value in update_data.items():
            setattr(permission, key, value)
     
            
        await db.commit()
        await db.refresh(permission)
        
        # Audit: UPDATE - capture after state and log
        try:
            user = request.state.user
            tenant_id = int(user.get('tenant_id')) if user.get('tenant_id') else None
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(permission)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")) if user.get("sub") else None,
                username=user.get("username"),
                entity_name="Permissions",
                entity_pk=str(id),
                operation="UPDATE",
                before_json=before_dict,
                after_json=after_dict,
                changed_keys=changed_keys,
                reason=request.headers.get('X-Change-Reason') or permission_description,
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        # Convert ORM model to Pydantic schema
        permission_out = await get_permission_by_id(request,permission.id, db)
        return {"msg": "Permission updated successfully", "data": permission_out}
    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message = "INTERNAL_SERVER_ERROR",
            details=f"Failed to update permission: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def delete_permission(request,id: int, db):
    try:
        existing_permission = await db.execute(select(Permissions).where(Permissions.id == id))
        permission = existing_permission.scalar_one_or_none()
        if not permission:
            raise NotFoundAPIError(f"Permission with id {id} not found")
        
        # BEFORE for audit
        before_dict = serialize_model(permission)

        # Delete the permission
        await db.delete(permission)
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
                entity_name="Permissions",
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
        
        return {"message": "Permission deleted successfully", "msg": "Clicked 'Delete Permission' and deleted permission successfully"}
    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message = "INTERNAL_SERVER_ERROR",
            details=f"Failed to delete permission: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR"
        )
        
