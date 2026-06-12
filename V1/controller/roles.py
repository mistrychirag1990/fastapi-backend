from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError
from sqlalchemy import select,func,or_
from V1.modules.models.tenants_and_user import Role as Roles, User
from V1.modules.schemas.tenants_and_users import RolesOut,RolesIn,RolesListOut
import io
import traceback
import re
from datetime import datetime, timezone
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import (
    ROLE_FETCHED, ROLE_LIST_FETCHED, ROLE_CREATED, ROLE_UPDATED,
    ROLE_DELETED, ROLE_NOT_FOUND, ROLE_ALREADY_EXISTS,
    CLICKED_ADD_ROLE, CLICKED_EDIT_ROLE, CLICKED_DELETE_ROLE
)


async def get_role_by_id(request,role_id, db):
    """Get a device by ID"""
    try: 
        user = request.state.user
       
        tenant_id = int(user.get("tenant_id"))
        
        result = await db.execute(select(Roles).where(Roles.id == role_id,Roles.tenant_id == tenant_id))
        role = result.scalar_one_or_none()
        if not role:
            raise NotFoundAPIError(
                message=f"Role with id {role_id} not found",
               details=f"Role with id {role_id} not found"
            )

        # Convert ORM model to Pydantic schema
        role_out = RolesOut.model_validate(role)
        role_out.msg = ROLE_FETCHED(role_name=role.name)

        return  role_out
    
    except Exception as e:
       
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message=f"INTERNAL_SERVER_ERROR",
            details=f"Failed to fetch role data: {str(e)}",
            status_code=500,
            msg=f"Failed to fetch role data: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
            )
        
def _build_filter_message(base_msg: str, **filters) -> str:
    """Build dynamic message based on applied filters"""
    filter_parts = []
    
    # Add search filter
    if filters.get('search'):
        filter_parts.append(f"search='{filters['search']}'")
    
    # Add status filter
    if filters.get('status') is not None:
        status_text = 'active' if filters['status'] else 'inactive'
        filter_parts.append(f"status={status_text}")
    
    # Add sorting info
    if filters.get('sort_by'):
        direction = 'ascending' if filters.get('ascending') else 'descending'
        filter_parts.append(f"sorted by {filters['sort_by']} ({direction})")
    
    # Build final message
    if filter_parts:
        return f"{base_msg} with filters: {', '.join(filter_parts)}"
    return base_msg

async def get_roles(request,db,skip,limit,sort_by,ascending,is_active,search_text):
    try:
        user = request.state.user
       
        tenant_id = int(user.get("tenant_id"))
        
        # Calculate offset from skip value
        offset = skip * limit
        
        # Start building the query
        query = select(Roles).where(Roles.tenant_id == tenant_id)
        
        # Add search filter if provided
       
        if is_active is not None:
            query = query.where(Roles.is_system == is_active)
            
        if search_text:
            query = query.where(
                or_(
                    Roles.code.ilike(f"%{search_text}%"),
                    Roles.name.ilike(f"%{search_text}%")
                )
            )
            
        # Add sorting
        if sort_by:
            sort_column = getattr(Roles, sort_by.value)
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
        Role = result.scalars().all()
        
        # Convert ORM models to Pydantic schemas
        role_outs = [RolesOut.model_validate(role) for role in Role]
        
         # Build dynamic message based on applied filters
        dynamic_msg = _build_filter_message(
            ROLE_LIST_FETCHED,
            search=search_text,
            status=is_active,
            sort_by=sort_by.value if sort_by else None,
            ascending=ascending
        )

        response =  RolesListOut(
            roles=role_outs,
            total=total_count,
            skip=skip,
            limit=limit,
            sort_by=sort_by,
            ascending=ascending,
            msg=dynamic_msg
        )
        
        # Convert ORM models to Pydantic schemas
        return response
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
                details=f"Failed to fetch Role list: {str(e)}",
                status_code=500,
                msg=f"Failed to fetch Role list: {str(e)}",
                error_code="INTERNAL_SERVER_ERROR"
            )

               
async def create_role(request,role_data: RolesIn, db):
    try:
        user = request.state.user
       
        tenant_id = int(user.get("tenant_id"))
        
        role_name = str(role_data.name).strip()
        existing_role = await db.execute(
                    select(Roles).where(
                        func.lower(func.trim(Roles.name)) == role_name.lower(),
                        Roles.tenant_id == tenant_id
                    )
                )
        if existing_role.scalar_one_or_none():
            raise BadRequestAPIError(
                message="Role with this name already exists",
                msg=f"Role '{role_name}' already exists",
                details=f"role '{role_name}' already exists"
            )
        # Create ORM object from DeviceIn data
        role_data = role_data.create_new()
        role_data["tenant_id"] = tenant_id
        
        new_role = Roles(**role_data)

        # Add and commit
        db.add(new_role)
        await db.commit()
        await db.refresh(new_role)  # Refresh to get generated fields like ID

        # Audit: CREATE
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_role)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")),
                username=user.get("username"),
                entity_name="Roles",
                entity_pk=str(new_role.id),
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
        role_out = await get_role_by_id(request,new_role.id, db)
        return {"msg": ROLE_CREATED(role_name=new_role.name), "data": role_out}
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to create role: {str(e)}",
            status_code=500,
            msg=f"Failed to create role: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def update_role(request,id: int, role_data: RolesIn, db):
    try:
        user = request.state.user
       
        tenant_id = int(user.get("tenant_id"))
        
        existing_role = await db.execute(select(Roles).where(Roles.id == id,Roles.tenant_id == tenant_id))
        role = existing_role.scalar_one_or_none()
        if not role:
            raise NotFoundAPIError(
                message=f"Role  not found",
                msg=f"Role with id {id} not found",
                details=f"Role with id {id} not found"
            )
        
        role_name = str(role_data.name).strip()
        already_used_username = await db.execute(select(Roles).where(func.lower(func.trim(Roles.name)) == role_name.lower(), Roles.id != id,Roles.tenant_id == tenant_id))
        if already_used_username.scalar_one_or_none():
            raise BadRequestAPIError(
                message="Role with this name already exists",
                details=f"role '{role_name}' already exists",
                msg=f"Role '{role_name}' already exists"
            )
        
        # Audit: UPDATE - capture before state
        before_dict = serialize_model(role)

        # Get update data
        update_data = role_data.update_existing()
        
        # Update the device attributes
        for key, value in update_data.items():
            setattr(role, key, value)
     
            
        await db.commit()
        await db.refresh(role)
        
        # Audit: UPDATE - capture after state and log
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(role)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")),
                username=user.get("username"),
                entity_name="Roles",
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
        role_out = await get_role_by_id(request,id, db)
        
        return {"msg": ROLE_UPDATED(role_name=role.name), "data": role_out}
    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to update role: {str(e)}",
            status_code=500,
            msg=f"Failed to update role: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def delete_role(request,id: int, db):
    try:
        user = request.state.user
       
        tenant_id = int(user.get("tenant_id"))
        
        existing_role = await db.execute(select(Roles).where(Roles.id == id,Roles.tenant_id == tenant_id))
        role = existing_role.scalar_one_or_none()
        if not role:
            raise NotFoundAPIError(
                message=f"Role  not found",
                details=f"Role with id {id} not found",
                msg=f"Role with id {id} not found"
            )
        role_name = role.name

        # Prevent delete if role is used by users
        in_use_result = await db.execute(
            select(func.count()).select_from(User).where(User.role_id == id, User.tenant_id == tenant_id)
        )
        in_use_count = in_use_result.scalar_one()
        if in_use_count and int(in_use_count) > 0:
            raise BadRequestAPIError(
                message="Role is in use and cannot be deleted",
                msg=f"{CLICKED_DELETE_ROLE} but cannot delete role '{role_name}' because it is assigned to users",
                details={"role_id": id, "role_name": role_name}
            )

         # BEFORE for audit
        before_dict = serialize_model(role)


        # Delete the role
        await db.delete(role)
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
                user_id=int(actor.get("sub")) if actor.get("sub") else None,
                username=actor.get("username"),
                entity_name="Roles",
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
        
        
        
        return {"msg": ROLE_DELETED(role_name=role_name), "message": "Role deleted successfully"}
    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to delete role: {str(e)}",
            status_code=500,
            msg=f"Failed to delete role: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
        
