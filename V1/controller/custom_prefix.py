from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import selectinload
from V1.modules.models.process import  CustomPrefix

from V1.modules.schemas.process import CustomPrefixOut, CustomPrefixIn, CustomPrefixListData
import traceback
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from V1.utils.audit import log_change, serialize_model

############################## CustomPrefix Controller Functions ##############################

async def get_all_custom_prefixes(request, db, skip: int = 0, limit: int = 100):
    """Get all custom prefixes for the tenant"""
    try:
        user = request.state.user
        tenant_id = int(user.get("tenant_id"))
        
        offset = skip * limit
        
        query = select(CustomPrefix).where(CustomPrefix.tenant_id == tenant_id)
        
        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        result_count = await db.execute(count_query)
        total_count = result_count.scalar_one()
        
        # Apply pagination
        query = query.offset(offset).limit(limit).order_by(CustomPrefix.created_at.desc())
        
        result = await db.execute(query)
        custom_prefixes = result.scalars().all()
        
        custom_prefix_outs = []
        for custom_prefix in custom_prefixes:
            custom_prefix_dict = {
                "id": custom_prefix.id,
                "tenant_id": custom_prefix.tenant_id,
                "prefix": custom_prefix.prefix,
                "created_at": custom_prefix.created_at,
                "updated_at": custom_prefix.updated_at
            }
            custom_prefix_outs.append(CustomPrefixOut.model_validate(custom_prefix_dict))
        
        response = CustomPrefixListData(
            custom_prefixes=custom_prefix_outs,
            total=total_count,
            skip=skip,
            limit=limit,
            msg="Custom prefixes fetched successfully"
        )
        
        return response
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="Failed to fetch custom prefixes",
            status_code=500,
            details=f"Failed to fetch custom prefixes: {str(e)}",
            msg="Failed to fetch custom prefixes",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def create_custom_prefix(request, custom_prefix_data: CustomPrefixIn, db):
    """Create a new custom prefix"""
    try:
        user = request.state.user
        user_id = int(user.get("sub"))
        tenant_id = int(user.get("tenant_id"))
        
        # Check if prefix already exists for this tenant
        existing_prefix = await db.execute(
            select(CustomPrefix).where(
                CustomPrefix.tenant_id == tenant_id,
                CustomPrefix.prefix == custom_prefix_data.prefix
            )
        )
        if existing_prefix.scalar_one_or_none():
            raise BadRequestAPIError(
                message="Prefix already exists",
                msg=f"Prefix '{custom_prefix_data.prefix}' already exists for this tenant",
                error_code="PREFIX_ALREADY_EXISTS"
            )
        
        custom_prefix_dict = custom_prefix_data.create_new()
        new_custom_prefix = CustomPrefix(**custom_prefix_dict)
        new_custom_prefix.tenant_id = tenant_id
        
        db.add(new_custom_prefix)
        await db.commit()
        await db.refresh(new_custom_prefix)
        
        # Audit: CREATE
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
                entity_name="CustomPrefix",
                entity_pk=str(new_custom_prefix.id),
                operation="CREATE",
                before_json=None,
                after_json=serialize_model(new_custom_prefix),
                changed_keys=list(new_custom_prefix.__dict__.keys()),
                reason=request.headers.get('X-Change-Reason'),
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        custom_prefix_out = CustomPrefixOut.model_validate({
            "id": new_custom_prefix.id,
            "tenant_id": new_custom_prefix.tenant_id,
            "prefix": new_custom_prefix.prefix,
            "created_at": new_custom_prefix.created_at,
            "updated_at": new_custom_prefix.updated_at
        })
        
        return {"msg": "Custom prefix created successfully", "data": custom_prefix_out}
        
    except Exception as e:
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError)):
            raise e
        raise APIError(
            message="Failed to create custom prefix",
            status_code=500,
            details=f"Failed to create custom prefix: {str(e)}",
            msg="Failed to create custom prefix",
            error_code="INTERNAL_SERVER_ERROR"
        )
