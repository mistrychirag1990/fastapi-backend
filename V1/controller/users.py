from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from V1.modules.models.tenants_and_user import User, Role
from V1.modules.models.process import ProcessDetail, ProcessWeight
from V1.modules.schemas.tenants_and_users import (
    UserIn,
    UserOut, 
    UserListData,
    UsersSortField
)
from V1.utils.verifications import get_password_hash
from V1.utils.db import settings
from datetime import datetime, timezone
import traceback
from typing import Optional
from V1.utils.audit import log_change, serialize_model
from V1.constant.message import (
    USER_CREATED, USER_UPDATED, USER_DELETED,
    USER_FETCHED, USER_LIST_FETCHED, USER_NOT_FOUND,
    USER_ALREADY_EXISTS,
    CLICKED_ADD_USER, CLICKED_EDIT_USER, CLICKED_DELETE_USER
)


def _build_filter_message(base_msg: str, **filters) -> str:
    """Build dynamic message based on applied filters"""
    filter_parts = []

    if filters.get('search'):
        filter_parts.append(f"search='{filters['search']}'")

    if filters.get('role_id'):
        filter_parts.append(f"role_id={filters['role_id']}")

    if filters.get('is_active') is not None:
        filter_parts.append(f"is_active={filters['is_active']}")

    if filters.get('sort_by'):
        direction = 'ascending' if filters.get('ascending') else 'descending'
        filter_parts.append(f"sorted by {filters['sort_by']} ({direction})")

    if filter_parts:
        return f"{base_msg} with filters: {', '.join(filter_parts)}"
    return base_msg


async def create_user(request, user_data:  UserIn, db):
    """
    Create a new user
    """
    try:
        user = request.state.user
        user_id = int(user.get("sub"))
        tenant_id = int(user.get("tenant_id"))
        
        # Check if user with username already exists
        result = await db.execute(
            select(User).where(User.username == user_data.username)
        )
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            raise BadRequestAPIError(
                message="User with this username already exists",
                msg=USER_ALREADY_EXISTS(username=user_data.username),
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
                    msg=f"{CLICKED_ADD_USER} but user with email '{user_data.email}' already exists",
                    details={"email": user_data.email}
                )
        
        # Hash the password
        if user_data.password:
            hashed_password = get_password_hash(user_data.password)
        else:
            hashed_password = get_password_hash(settings.USER_DEFAULT_PASSWORD)
        
        # Create new user
        new_user = User(
            tenant_id=tenant_id,
            role_id=user_data.role_id,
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
        
        # Audit: CREATE
        try:
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(new_user)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=user_id,
                username=user.get("username"),
                entity_name="User",
                entity_pk=str(new_user.id),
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
        user_out = await get_user_by_id(request, new_user.id, db)
        return {"msg": USER_CREATED(username=new_user.username), "data": user_out}
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to create user: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_ADD_USER} but failed to create user: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_user_by_id(request, user_id: int, db):
    """
    Get a user by ID
    """
    try:
        user = request.state.user
       
        tenant_id = int(user.get("tenant_id"))
        
        result = await db.execute(
            select(User)
            .options(selectinload(User.role))
            .where(User.id == user_id, User.tenant_id == tenant_id)
        )
        user_obj = result.scalar_one_or_none()
        
        if not user_obj:
            raise NotFoundAPIError(
                message=f"User with id {user_id} not found",
                msg=USER_NOT_FOUND(),
                details={"user_id": user_id}
            )
        
        # Convert ORM object to Pydantic model
        user_detail = UserOut.model_validate(user_obj)
        
        # Add role details if role exists
        if user_obj.role:
            user_detail.role_name = user_obj.role.name
            user_detail.role_code = user_obj.role.code

        user_detail.msg = USER_FETCHED(username=user_detail.username)
        return user_detail
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to retrieve user: {str(e)}",
            status_code=500,
            msg=f"{USER_FETCHED()} but failed to fetch user data: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def get_all_users(request, db, skip: int = 0, limit: int = 100, is_active: Optional[bool] = None, ascending: bool = False, sort_by: Optional[UsersSortField] = None, role_id: Optional[int] = None, search_text: Optional[str] = None):
    """
    Get all users with optional filtering and pagination
    """
    try:
        user = request.state.user
       
        tenant_id = int(user.get("tenant_id"))
        
        # Calculate offset from skip value
        offset = skip * limit
        
        # Build query with filters and join with Role
        query = select(User).options(selectinload(User.role)).where(User.tenant_id == tenant_id)
        
        if is_active is not None:
            query = query.where(User.is_active == is_active)
        
        if role_id:
            query = query.where(User.role_id == role_id)
        
        if search_text:
            query = query.where(
                or_(
                    User.username.ilike(f"%{search_text}%"),
                    User.full_name.ilike(f"%{search_text}%"),
                    User.email.ilike(f"%{search_text}%")
                )
            )
        
        # Add sorting
        if sort_by:
            sort_column = getattr(User, sort_by.value)
            if ascending:
                query = query.order_by(sort_column.asc())
            else:
                query = query.order_by(sort_column.desc())
        
        # Get total count (before pagination)
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total_count = total_result.scalar_one()
        
        # Apply pagination
        query = query.offset(offset).limit(limit)
        
        result = await db.execute(query)
        users = result.scalars().all()
        
        # Convert ORM objects to Pydantic models and add role details
        users_data = []
        for user_obj in users:
            user_out = UserOut.model_validate(user_obj)
            if user_obj.role:
                user_out.role_name = user_obj.role.name
                user_out.role_code = user_obj.role.code
            users_data.append(user_out)
        
        list_data = UserListData(
            users=users_data,
            total=total_count,
            skip=skip,
            limit=limit,
            msg=_build_filter_message(
                USER_LIST_FETCHED,
                search=search_text,
                role_id=role_id,
                is_active=is_active,
                sort_by=sort_by.value if sort_by else None,
                ascending=ascending
            )
        )

        return list_data
        
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to retrieve User: {str(e)}",
            status_code=500,
            msg=f"{USER_LIST_FETCHED} but failed to fetch users list: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def update_user(request, user_id: int, user_data: UserIn, db):
    """
    Update a user by ID
    """
    try:
        user = request.state.user
       
        tenant_id = int(user.get("tenant_id"))
        # Find user
        result = await db.execute(
            select(User).where(User.id == user_id,User.tenant_id == tenant_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundAPIError(
                message=f"User with id {user_id} not found",
                msg=USER_NOT_FOUND(),
                details={"user_id": user_id}
            )

      
        # Check if username is being updated and if it already exists
        if user_data.username and user_data.username != user.username:
            username_check = await db.execute(
                select(User).where(User.username == user_data.username,User.tenant_id == tenant_id)
            )
            existing_user = username_check.scalar_one_or_none()
            if existing_user:
                raise BadRequestAPIError(
                    message="User with this username already exists",
                    msg=f"{CLICKED_EDIT_USER} but another user with username '{user_data.username}' already exists",
                    details={"username": user_data.username}
                )
        
        # Check if email is being updated and if it already exists
        if user_data.email and user_data.email != user.email:
            email_check = await db.execute(
                select(User).where(User.email == user_data.email,User.tenant_id == tenant_id)
            )
            existing_email = email_check.scalar_one_or_none()
            if existing_email:
                raise BadRequestAPIError(
                    message="User with this email already exists",
                    msg=f"{CLICKED_EDIT_USER} but another user with email '{user_data.email}' already exists",
                    details={"email": user_data.email}
                )
        
        # Audit: UPDATE - capture before state
        before_dict = serialize_model(user)
        
        # Update fields if provided
        if user_data.role_id is not None:
            user.role_id = user_data.role_id
        if user_data.username is not None:
            user.username = user_data.username
        if user_data.full_name is not None:
            user.full_name = user_data.full_name
        if user_data.email is not None:
            user.email = user_data.email
        if user_data.mobile is not None:
            user.mobile = user_data.mobile
        if user_data.is_active is not None:
            user.is_active = user_data.is_active
        if user_data.password is not None:
            user.password = get_password_hash(user_data.password)
        
        user.updated_at = datetime.now(timezone.utc)
        
        await db.commit()
        await db.refresh(user)
        
        # Audit: UPDATE - capture after state and log
        try:
            current_user = request.state.user
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            after_dict = serialize_model(user)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            
            changed_keys = [k for k in after_dict.keys() if before_dict.get(k) != after_dict.get(k)]
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=int(current_user.get("sub")),
                username=current_user.get("username"),
                entity_name="User",
                entity_pk=str(user_id),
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
        user_detail = await get_user_by_id(request, user_id, db)
        return {"msg": USER_UPDATED(username=user.username), "data": user_detail}
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to update user: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_EDIT_USER} but failed to update user: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


async def delete_user(request, user_id: int, db):
    """
    Delete a user by ID (soft delete by setting is_active to False)
    """
    try:
        user = request.state.user
       
        tenant_id = int(user.get("tenant_id"))
        
        # Get current user from request state
        user_payload = request.state.user
        current_user_id = user_payload.get("sub")
        
        # Prevent self-deletion
        if str(current_user_id) == str(user_id):
            raise BadRequestAPIError(
                message="You cannot delete your own account",
                msg=f"{CLICKED_DELETE_USER} but cannot delete your own account",
                details={"user_id": user_id}
            )
        
        # Find user
        result = await db.execute(
            select(User).where(User.id == user_id,User.tenant_id == tenant_id)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise NotFoundAPIError(
                message=f"User with id {user_id} not found",
                msg=USER_NOT_FOUND(),
                details={"user_id": user_id}
            )

        deleted_username = user.username
        
        # Prevent delete if user is used in process details or weights
        in_use_result = await db.execute(
            select(func.count()).select_from(ProcessDetail).where(
                or_(ProcessDetail.created_by == user_id, ProcessDetail.updated_by == user_id),
                ProcessDetail.tenant_id == tenant_id
            )
        )
        in_use_count = in_use_result.scalar_one()
        
        # Also check process weights
        if not in_use_count or int(in_use_count) == 0:
            in_use_result = await db.execute(
                select(func.count()).select_from(ProcessWeight).where(
                    or_(ProcessWeight.created_by == user_id, ProcessWeight.updated_by == user_id),
                    ProcessWeight.tenant_id == tenant_id
                )
            )
            in_use_count = in_use_result.scalar_one()
        
        if in_use_count and int(in_use_count) > 0:
            raise BadRequestAPIError(
                message="User is in use and cannot be deleted",
                msg=f"{CLICKED_DELETE_USER} but cannot delete user '{deleted_username}' because it is referenced in process records",
                details={"user_id": user_id, "username": deleted_username}
            )
        
        # BEFORE for audit
        before_dict = serialize_model(user)
        
        # Soft delete: set is_active to False
        user.is_active = False
        user.updated_at = datetime.now(timezone.utc)
        
        await db.delete(user)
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
                entity_name="User",
                entity_pk=str(user_id),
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
            "message": "User deleted successfully",
            "msg": USER_DELETED(username=deleted_username)
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message=f"Failed to delete user: {str(e)}",
            status_code=500,
            msg=f"{CLICKED_DELETE_USER} but failed to delete user: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )


