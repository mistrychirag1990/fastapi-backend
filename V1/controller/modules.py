from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select, func, or_
from V1.modules.models.tenants_and_user import Module as Modules
from V1.modules.schemas.tenants_and_users import ModulesOut,ModulesIn,ModulesListOut
import traceback
from datetime import datetime, timezone
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import get_success_message, get_list_fetched_message


async def get_module_by_id(request, module_id, db):
    """
    Get a module by ID
    """
    try: 
        
        result = await db.execute(select(Modules).where(Modules.id == module_id))
        module = result.scalar_one_or_none()
        if not module:
            raise NotFoundAPIError(f"Module with id {module_id} not found")

        # Convert ORM model to Pydantic schema
        module_out = ModulesOut.model_validate(module)
        return module_out
    
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to fetch module: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def get_modules(request, db, sort_by, ascending, status, search_text):
    """
    Get all modules with optional filters, search, and sorting
    """
    try:
        # Calculate offset from skip value
        # offset = skip * limit
        
        # Start building the query
        query = select(Modules)
        
        # Add search filter if provided
       
        if status is not None:
            status_int = 1 if status else 0
            query = query.where(Modules.status == status_int)
            
        if search_text:
            query = query.where(
                or_(
                    Modules.code.ilike(f"%{search_text}%"),
                    Modules.description.ilike(f"%{search_text}%")
                )
            )
            
        # Add sorting
        if sort_by:
            sort_column = getattr(Modules, sort_by.value)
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
        modules = result.scalars().all()
        
        # Convert ORM models to Pydantic schemas
        module_outs = [ModulesOut.model_validate(module) for module in modules]
        response =  ModulesListOut(
            modules=module_outs,
            total=total_count,
            # skip=0,
            # limit=10,
            sort_by=sort_by,
            ascending=ascending
        )
        
        # Convert ORM models to Pydantic schemas
        return response
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to fetch modules: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR"
        )

               
async def create_module(request, module_data: ModulesIn, db):
    """
    Create a new module
    """
    try:
        # Check if module with same code already exists
        module_code = str(module_data.code).strip()
        existing_module = await db.execute(
            select(Modules).where(
                func.lower(func.trim(Modules.code)) == module_code.lower()
            )
        )
        if existing_module.scalar_one_or_none():
            raise BadRequestAPIError(
                message="Module with this code already exists",
                details=f"Module '{module_code}' already exists"
            )
        
        # Create new module using schema method
        module_dict = module_data.create_new()
        new_module = Modules(**module_dict)

        # Add and commit
        db.add(new_module)
        await db.commit()
        await db.refresh(new_module)

        # Audit: CREATE
        try:
            user = request.state.user
            tenant_id = int(user.get('tenant_id')) if user.get('tenant_id') else None
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_module)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")) if user.get("sub") else None,
                username=user.get("username"),
                entity_name="Modules",
                entity_pk=str(new_module.id),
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
        module_out = ModulesOut.model_validate(new_module)
        return {"message": "Module created successfully", "data": module_out}
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to create module: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def update_module(request, id: int, module_data: ModulesIn, db):
    """
    Update a module by ID
    """
    try:
        # Find module
        existing_module = await db.execute(select(Modules).where(Modules.id == id))
        module = existing_module.scalar_one_or_none()
        if not module:
            raise NotFoundAPIError(
                message="Module not found",
                details=f"Module with id {id} not found"
            )
        
        # Check if code is being changed and already exists
        if module_data.code and module_data.code != module.code:
            code_check = await db.execute(
                select(Modules).where(
                    func.lower(func.trim(Modules.code)) == module_data.code.lower(),
                    Modules.id != id
                )
            )
            if code_check.scalar_one_or_none():
                raise BadRequestAPIError(
                    message="Module with this code already exists",
                    details=f"Module '{module_data.code}' already exists"
                )

        # Audit: UPDATE - capture before state
        before_dict = serialize_model(module)
        
        # Get update data using schema method
        update_data = module_data.update_existing()
        
        # Update the module attributes
        for key, value in update_data.items():
            setattr(module, key, value)
     
        await db.commit()
        await db.refresh(module)
        
        # Audit: UPDATE - capture after state and log
        try:
            user = request.state.user
            tenant_id = int(user.get('tenant_id')) if user.get('tenant_id') else None
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(module)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")) if user.get("sub") else None,
                username=user.get("username"),
                entity_name="Modules",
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
        module_out = ModulesOut.model_validate(module)
        return {"message": "Module updated successfully", "data": module_out}
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to update module: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR"
        )
        
async def delete_module(request, id: int, db):
    """
    Delete a module by ID
    """
    try:
        # Find module
        existing_module = await db.execute(select(Modules).where(Modules.id == id))
        module = existing_module.scalar_one_or_none()
        if not module:
            raise NotFoundAPIError(
                message="Module not found",
                details=f"Module with id {id} not found"
            )

        # BEFORE for audit
        before_dict = serialize_model(module)

        # Delete the module
        await db.delete(module)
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
                entity_name="Modules",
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
        
        return {"message": "Module deleted successfully", "msg": "Clicked 'Delete Module' and deleted module successfully"}
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to delete module: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR"
        )
        
