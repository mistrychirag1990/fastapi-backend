from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select, func
from V1.modules.models.meterials import Materials
from V1.modules.models.process import ProcessDetail
from V1.modules.schemas.meterials import (
    MaterialIn,
    MaterialOut, 
    MaterialListData
)
from datetime import datetime, timezone
import traceback
from typing import Optional
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import (
    MATERIAL_CREATED, MATERIAL_UPDATED, MATERIAL_DELETED,
    MATERIAL_FETCHED, MATERIAL_LIST_FETCHED, MATERIAL_NOT_FOUND,
    CLICKED_ADD_MATERIAL, CLICKED_EDIT_MATERIAL, CLICKED_DELETE_MATERIAL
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


async def create_materials(request, materials_data: MaterialIn, db):
    """
    Create a new material
    """
    try:
        user = request.state.user
        tenant_id = int(user.get('tenant_id'))
        
        # Check if material code already exists (if provided)
        if materials_data.material_code:
            result = await db.execute(
                select(Materials).where(Materials.material_code == materials_data.material_code)
            )
            existing_code = result.scalar_one_or_none()
            
            if existing_code:
                raise BadRequestAPIError(
                    message="Material with this code already exists",
                    msg=f"{CLICKED_ADD_MATERIAL} but material with code '{materials_data.material_code}' already exists"
                )
        
        # Create new material using schema method
        material_dict = materials_data.create_new()
        material_dict['tenant_id'] = tenant_id
        new_material = Materials(**material_dict)
        
        db.add(new_material)
        await db.commit()
        await db.refresh(new_material)
        
        # Audit: CREATE
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_material)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")),
                username=user.get("username"),
                entity_name="Materials",
                entity_pk=str(new_material.id),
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
        material_out = MaterialOut.model_validate(new_material)
        return {"msg": MATERIAL_CREATED(material_name=new_material.name), "data": material_out}
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to create material",
            details=f"Failed to create material: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_ADD_MATERIAL} but failed to create material: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_materials_by_id(request, material_id: int, db):
    """
    Get a material by ID
    """
    try:
        result = await db.execute(
            select(Materials).where(Materials.id == material_id)
        )
        material = result.scalar_one_or_none()
        
        if not material:
            raise NotFoundAPIError(
                message=f"Material with id {material_id} not found",
                msg=MATERIAL_NOT_FOUND()
            )
        
        # Convert ORM object to Pydantic model
        material_detail = MaterialOut.model_validate(material)
        material_detail.msg = MATERIAL_FETCHED(material_name=material.name)
        return material_detail
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to fetch material",
            details=f"Failed to fetch material: {str(e)}",
            status_code=500,
            msg=f"{MATERIAL_FETCHED()} but failed to fetch material data: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_all_materials(request, db, skip: int = 0, limit: int = 100, search: Optional[str] = None, active: Optional[bool] = None):
    """
    Get all materials with optional search and pagination
    """
    try:
        # Build base query with filters
        query = select(Materials)
        
        if active is not None:
            query = query.where(Materials.is_active == active)
        
        # Build search conditions once
        search_conditions = None
        if search:
            search_conditions = (
                (Materials.name.ilike(f"%{search}%")) |
                (Materials.material_code.ilike(f"%{search}%")) |
                (Materials.description.ilike(f"%{search}%"))
            )
            query = query.where(search_conditions)
        
        # Get total count using the same search conditions
        count_query = select(func.count()).select_from(Materials)
        if active is not None:
            count_query = count_query.where(Materials.is_active == active)
        if search_conditions is not None:
            count_query = count_query.where(search_conditions)
        
        total_result = await db.execute(count_query)
        total_count = total_result.scalar()
        
        offset = skip * limit
        
        # Apply pagination and ordering
        query = query.order_by(Materials.created_at.desc()).offset(offset).limit(limit)
        
        result = await db.execute(query)
        materials = result.scalars().all()
        
        # Convert ORM objects to Pydantic models
        materials_data = [MaterialOut.model_validate(material) for material in materials]
        
        list_data = MaterialListData(
            materials=materials_data,
            total=total_count,
            skip=skip,
            limit=limit,
            msg=_build_filter_message(MATERIAL_LIST_FETCHED, search=search, active=active)
        )
        
        return list_data
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to fetch materials list",
            details=f"Failed to fetch materials list: {str(e)}",
            status_code=500,
            msg=f"{MATERIAL_LIST_FETCHED} but failed to fetch materials list: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def update_materials(request, material_id: int, material_data: MaterialIn, db):
    """
    Update a material by ID
    """
    try:
        # Find material
        result = await db.execute(
            select(Materials).where(Materials.id == material_id)
        )
        material = result.scalar_one_or_none()
        
        if not material:
            raise NotFoundAPIError(
                message=f"Material with id {material_id} not found",
                msg=MATERIAL_NOT_FOUND()
            )
        
        # Check if material code is being updated and if it already exists
        if material_data.material_code and material_data.material_code != material.material_code:
            code_check = await db.execute(
                select(Materials).where(Materials.material_code == material_data.material_code)
            )
            existing_code = code_check.scalar_one_or_none()
            if existing_code:
                raise BadRequestAPIError(
                    message="Material with this code already exists",
                    msg=f"{CLICKED_EDIT_MATERIAL} but another material with code '{material_data.material_code}' already exists"
                )
        
        # Audit: UPDATE - capture before state
        user = request.state.user
        tenant_id = int(user.get('tenant_id'))
        before_dict = serialize_model(material)
        
        # Get update data using schema method
        update_data = material_data.update_existing()
        
        # Update the material attributes
        for key, value in update_data.items():
            setattr(material, key, value)
        
        await db.commit()
        await db.refresh(material)
        
        # Audit: UPDATE - capture after state and log
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(material)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")),
                username=user.get("username"),
                entity_name="Materials",
                entity_pk=str(material_id),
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
        material_out = MaterialOut.model_validate(material)
        return {"msg": MATERIAL_UPDATED(material_name=material.name), "data": material_out}
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to update material",
            details=f"Failed to update material: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_EDIT_MATERIAL} but failed to update material: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def delete_materials(request, material_id: int, db):
    """
    Delete a material by ID (hard delete)
    """
    try:
        # Find material
        result = await db.execute(
            select(Materials).where(Materials.id == material_id)
        )
        material = result.scalar_one_or_none()
        
        if not material:
            raise NotFoundAPIError(
                message=f"Material with id {material_id} not found",
                msg=MATERIAL_NOT_FOUND()
            )

        material_name = material.name

        # Prevent delete if material is used in process details
        in_use_result = await db.execute(
            select(func.count()).select_from(ProcessDetail).where(ProcessDetail.material_id == material_id)
        )
        in_use_count = in_use_result.scalar_one()
        if in_use_count and int(in_use_count) > 0:
            raise BadRequestAPIError(
                message="Material is in use and cannot be deleted",
                msg=f"{CLICKED_DELETE_MATERIAL} but cannot delete material '{material_name}' because it is used in process details",
                details={"material_id": material_id, "material_name": material_name}
            )
        
        # BEFORE for audit
        before_dict = serialize_model(material)
        
        # Hard delete the material
        await db.delete(material)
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
                entity_name="Materials",
                entity_pk=str(material_id),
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
            "message": f"Material deleted successfully",
            "msg": MATERIAL_DELETED(material_name=material_name)
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to delete material",
            details=f"Failed to delete material: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_DELETE_MATERIAL} but failed to delete material: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
