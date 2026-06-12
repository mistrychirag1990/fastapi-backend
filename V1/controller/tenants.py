from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from V1.modules.models.tenants_and_user import Tenant, TenantSubscription, Role, User
from V1.modules.schemas.tenants_and_users import (
    TenantIn,
    TenantListData,
    TenantOut,
    UserIn,
    UserOut
)
from V1.utils.verifications import get_password_hash
from V1.utils.db import settings
from datetime import datetime, timezone
import traceback
from typing import Optional
from V1.controller.users import get_user_by_id
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import (
    TENANT_CREATED, TENANT_UPDATED, TENANT_DELETED,
    TENANT_FETCHED, TENANT_LIST_FETCHED, TENANT_NOT_FOUND,
    TENANT_ALREADY_EXISTS,
    CLICKED_ADD_TENANT, CLICKED_EDIT_TENANT, CLICKED_DELETE_TENANT
)


def _build_filter_message(base_msg: str, **filters) -> str:
    """Build dynamic message based on applied filters"""
    filter_parts = []

    if filters.get('status'):
        filter_parts.append(f"status='{filters['status']}'")

    if filter_parts:
        return f"{base_msg} with filters: {', '.join(filter_parts)}"
    return base_msg


async def create_tenant(request, tenant_data: TenantIn, db):
    """
    Create a new tenant with optional subscription
    """
    try:
        # Check if tenant with code already exists
        result = await db.execute(
            select(Tenant).where(Tenant.code == tenant_data.code)
        )
        existing_tenant = result.scalar_one_or_none()
        
        if existing_tenant:
            raise BadRequestAPIError(
                message="Tenant with this code already exists",
                msg=TENANT_ALREADY_EXISTS(tenant_code=tenant_data.code),
                details={"code": tenant_data.code}
            )
        
        # Create new tenant
        new_tenant = Tenant(
            code=tenant_data.code,
            legal_name=tenant_data.legal_name,
            trade_name=tenant_data.trade_name,
            address_line1=tenant_data.address_line1,
            address_line2=tenant_data.address_line2,
            city=tenant_data.city,
            state=tenant_data.state,
            country=tenant_data.country,
            pincode=tenant_data.pincode,
            timezone=tenant_data.timezone,
            default_language=tenant_data.default_language,
            status=tenant_data.status,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        
        db.add(new_tenant)
        await db.commit()
        await db.refresh(new_tenant)
        
        # Create subscription if provided
        if tenant_data.subscription:
            subscription = TenantSubscription(
                tenant_id=new_tenant.id,
                plan_name=tenant_data.subscription.plan_name,
                max_users=tenant_data.subscription.max_users,
                start_date=tenant_data.subscription.start_date,
                end_date=tenant_data.subscription.end_date,
                is_auto_renew=tenant_data.subscription.is_auto_renew,
                billing_cycle=tenant_data.subscription.billing_cycle,
                license_key_hash=tenant_data.subscription.license_key_hash,
                status=tenant_data.subscription.status,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            db.add(subscription)
            await db.commit()
            await db.refresh(subscription)
        
        # Refresh tenant to get updated relationships
        await db.refresh(new_tenant)
        
        # Audit: CREATE
        try:
            user = request.state.user
            tenant_id = new_tenant.id
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_tenant)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")) if user.get("sub") else None,
                username=user.get("username") if user else None,
                entity_name="Tenant",
                entity_pk=str(new_tenant.id),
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
        tenant_out = await get_tenant_by_id(request, new_tenant.id, db)
        return {"msg": TENANT_CREATED(tenant_code=new_tenant.code), "data": tenant_out}
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to create tenant: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_ADD_TENANT} but failed to create tenant: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_tenant_by_id(request, tenant_id: int, db):
    """
    Get a tenant by ID with subscription data
    """
    try:
        result = await db.execute(
            select(Tenant)
            .options(selectinload(Tenant.subscriptions))
            .where(Tenant.id == tenant_id)
        )
        tenant = result.scalar_one_or_none()
        
        if not tenant:
            raise NotFoundAPIError(
                message=f"Tenant with id {tenant_id} not found",
                msg=TENANT_NOT_FOUND(),
                details={"tenant_id": tenant_id}
            )
        
        # Convert ORM object to Pydantic model
        tenant_out = TenantOut.model_validate(tenant)
        tenant_out.msg = TENANT_FETCHED(tenant_code=getattr(tenant_out, 'code', None))
        return tenant_out
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to retrieve tenant: {str(e)}",
            status_code=500,
            msg=f"{TENANT_FETCHED()} but failed to fetch tenant data: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_all_tenants(request, db, skip: int = 0, limit: int = 100, status: Optional[str] = None):
    """
    Get all tenants with optional filtering and pagination, including subscription data
    """
    try:
        # Build query with filters
        query = select(Tenant).options(selectinload(Tenant.subscriptions))
        
        if status:
            query = query.where(Tenant.status == status)
        
        # Get total count
        count_query = select(func.count()).select_from(Tenant)
        if status:
            count_query = count_query.where(Tenant.status == status)
        
        total_result = await db.execute(count_query)
        total_count = total_result.scalar()
        
        # Apply pagination and ordering
        query = query.order_by(Tenant.created_at.desc()).offset(skip).limit(limit)
        
        result = await db.execute(query)
        tenants = result.scalars().all()
        
        # Convert ORM objects to Pydantic models
        tenants_data = [TenantOut.model_validate(tenant) for tenant in tenants]
        
        list_data = TenantListData(
            tenants=tenants_data,
            total=total_count,
            skip=skip,
            limit=limit,
            msg=_build_filter_message(TENANT_LIST_FETCHED, status=status)
        )
        
        return list_data
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to retrieve tenants: {str(e)}",
            status_code=500,
            msg=f"{TENANT_LIST_FETCHED} but failed to fetch tenants list: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def update_tenant(request, tenant_id: int, tenant_data: TenantIn, db):
    """
    Update a tenant by ID
    """
    try:
        # Find tenant
        result = await db.execute(
            select(Tenant).where(Tenant.id == tenant_id)
        )
        tenant = result.scalar_one_or_none()
        
        if not tenant:
            raise NotFoundAPIError(
                message=f"Tenant with id {tenant_id} not found",
                msg=TENANT_NOT_FOUND(),
                details={"tenant_id": tenant_id}
            )
        
        # Check if code is being updated and if it already exists
        if tenant_data.code and tenant_data.code != tenant.code:
            code_check = await db.execute(
                select(Tenant).where(Tenant.code == tenant_data.code)
            )
            existing_tenant = code_check.scalar_one_or_none()
            if existing_tenant:
                raise BadRequestAPIError(
                    message="Tenant with this code already exists",
                    msg=f"{CLICKED_EDIT_TENANT} but {TENANT_ALREADY_EXISTS(tenant_code=tenant_data.code)}",
                    details={"code": tenant_data.code}
                )
        
        # Audit: UPDATE - capture before state
        before_dict = serialize_model(tenant)
        
        # Update fields if provided
        if tenant_data.code is not None:
            tenant.code = tenant_data.code
        if tenant_data.legal_name is not None:
            tenant.legal_name = tenant_data.legal_name
        if tenant_data.trade_name is not None:
            tenant.trade_name = tenant_data.trade_name
        if tenant_data.address_line1 is not None:
            tenant.address_line1 = tenant_data.address_line1
        if tenant_data.address_line2 is not None:
            tenant.address_line2 = tenant_data.address_line2
        if tenant_data.city is not None:
            tenant.city = tenant_data.city
        if tenant_data.state is not None:
            tenant.state = tenant_data.state
        if tenant_data.country is not None:
            tenant.country = tenant_data.country
        if tenant_data.pincode is not None:
            tenant.pincode = tenant_data.pincode
        if tenant_data.timezone is not None:
            tenant.timezone = tenant_data.timezone
        if tenant_data.default_language is not None:
            tenant.default_language = tenant_data.default_language
        if tenant_data.status is not None:
            tenant.status = tenant_data.status
        
        tenant.updated_at = datetime.now(timezone.utc)
        
        await db.commit()
        await db.refresh(tenant)
        
        # Audit: UPDATE - capture after state and log
        try:
            user = request.state.user
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(tenant)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(user.get("sub")) if user.get("sub") else None,
                username=user.get("username") if user else None,
                entity_name="Tenant",
                entity_pk=str(tenant_id),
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
        
        # Convert ORM object to Pydantic model using get_tenant_by_id
        tenant_out = await get_tenant_by_id(request, tenant_id, db)
        return {"msg": TENANT_UPDATED(tenant_code=tenant.code), "data": tenant_out}
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to update tenant: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_EDIT_TENANT} but failed to update tenant: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def delete_tenant(request, tenant_id: int, db):
    """
    Delete a tenant by ID (soft delete by setting status to closed)
    """
    try:
        # Find tenant
        result = await db.execute(
            select(Tenant).where(Tenant.id == tenant_id)
        )
        tenant = result.scalar_one_or_none()
        
        if not tenant:
            raise NotFoundAPIError(
                message=f"Tenant with id {tenant_id} not found",
                msg=TENANT_NOT_FOUND(),
                details={"tenant_id": tenant_id}
            )

        tenant_code = tenant.code
        
        # BEFORE for audit
        before_dict = serialize_model(tenant)
        
        # Soft delete: set status to closed
        tenant.status = "closed"
        tenant.updated_at = datetime.now(timezone.utc)
        
        await db.commit()
        
        # Audit: DELETE (soft delete)
        try:
            actor = getattr(request.state, 'user', {}) or {}
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            after_dict = serialize_model(tenant)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=int(actor.get('tenant_id')) if actor.get('tenant_id') else None,
                user_id=int(actor.get("sub")) if actor.get("sub") else None,
                username=actor.get("username"),
                entity_name="Tenant",
                entity_pk=str(tenant_id),
                operation="DELETE",
                before_json=before_dict,
                after_json=after_dict,
                changed_keys=["status", "updated_at"],
                reason=request.headers.get('X-Change-Reason'),
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        return {
            "message": "Tenant deleted successfully",
            "msg": TENANT_DELETED(tenant_code=tenant_code)
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to delete tenant: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_DELETE_TENANT} but failed to delete tenant: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )

async def create_tenant_user(request, user_data: UserIn, db):
    """
    Create a user for a tenant. If no role_id is provided, assigns admin role.
    If admin role doesn't exist for the tenant, creates it first.
    """
    try:
        # Verify tenant exists
        tenant_result = await db.execute(
            select(Tenant).where(Tenant.id == user_data.tenant_id)
        )
        tenant = tenant_result.scalar_one_or_none()
        
        if not tenant:
            raise NotFoundAPIError(
                message="Tenant not found",
                details={"tenant_id": user_data.tenant_id}
            )
        
        # Check if user with username already exists
        username_check = await db.execute(
            select(User).where(User.username == user_data.username)
        )
        existing_user = username_check.scalar_one_or_none()
        
        if existing_user:
            raise BadRequestAPIError(
                message="User with this username already exists",
                details={"username": user_data.username}
            )
        
        # Check if email already exists (if provided)
        if user_data.email:
            email_check = await db.execute(
                select(User).where(User.email == user_data.email)
            )
            existing_email = email_check.scalar_one_or_none()
            if existing_email:
                raise BadRequestAPIError(
                    message="User with this email already exists",
                    details={"email": user_data.email}
                )
        
        # Handle role assignment
        role_id = user_data.role_id
        
        if not role_id:
            # Look for admin role for this tenant
            admin_role_result = await db.execute(
                select(Role).where(
                    Role.tenant_id == user_data.tenant_id,
                    Role.code == "ADMIN"
                )
            )
            admin_role = admin_role_result.scalar_one_or_none()
            
            # If admin role doesn't exist, create it
            if not admin_role:
                admin_role = Role(
                    tenant_id=user_data.tenant_id,
                    code="ADMIN",
                    name="Administrator",
                    description="Full system access and control",
                    is_system=True
                )
                db.add(admin_role)
                await db.commit()
                await db.refresh(admin_role)
            
            role_id = admin_role.id
        else:
            # Verify the provided role exists and belongs to the same tenant
            role_check = await db.execute(
                select(Role).where(
                    Role.id == role_id,
                    Role.tenant_id == user_data.tenant_id
                )
            )
            role = role_check.scalar_one_or_none()
            if not role:
                raise BadRequestAPIError(
                    message="Role not found or does not belong to this tenant",
                    details={"role_id": role_id, "tenant_id": user_data.tenant_id}
                )
        
        # Hash the password
        if user_data.password:
            hashed_password = get_password_hash(user_data.password)
        else:
            hashed_password = get_password_hash(settings.USER_DEFAULT_PASSWORD)
        
        # Create new user
        new_user = User(
            tenant_id=user_data.tenant_id,
            role_id=role_id,
            username=user_data.username,
            full_name=user_data.full_name,
            email=user_data.email,
            mobile=user_data.mobile,
            password=hashed_password,
            is_active=user_data.is_active if user_data.is_active is not None else True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
        
        # Convert ORM object to Pydantic model
        user_out = await get_user_by_id(request, new_user.id, db)
        return {
            "msg": "Tenant user created successfully",
            "data": user_out,
            "message": "Tenant user created successfully"
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to create tenant user: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_ADD_TENANT} but failed to create tenant user: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )