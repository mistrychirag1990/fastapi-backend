from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError
from sqlalchemy import select
from V1.modules.models.tenants_and_user import User
from V1.modules.schemas.tenants_and_users import LoginIn, RefreshTokenIn, ChangePasswordIn, ForgotPasswordIn, ResetPasswordIn
from V1.utils.verifications import (
    verify_password,
    create_access_token,
    get_password_hash,
    create_password_reset_token,
    verify_password_reset_token,
)
from datetime import datetime, timezone, timedelta
from V1.utils.db import settings
from V1.utils.encryption import encrypt_data
from V1.utils.utility_funcations import get_user_modules
from jose import jwt, JWTError
import traceback
from V1.utils.audit import serialize_model, log_change
from V1.constant.message import (
    AUTH_LOGIN_SUCCESS, AUTH_LOGOUT_SUCCESS, AUTH_TOKEN_REFRESH_SUCCESS,
    AUTH_INVALID_CREDENTIALS, AUTH_ACCOUNT_INACTIVE, AUTH_PASSWORD_CHANGED,
    AUTH_PASSWORD_RESET_INITIATED
)

async def user_login(request, login_data: LoginIn, db):
    """
    Authenticate user and return access tokens
    """
    try:
        # Find user by email
        result = await db.execute(
            select(User).where(User.username == login_data.username)
        )
        user = result.scalar_one_or_none()
        username = login_data.username
        
        if not user:
            raise BadRequestAPIError(
                message="Invalid username or password",
                msg=AUTH_INVALID_CREDENTIALS(login_data.username),
                details={"username": login_data.username}
            )
        
        # Verify password
        if not user.password or not verify_password(login_data.password, user.password):
            raise BadRequestAPIError(
                message="Invalid username or password",
                msg=AUTH_INVALID_CREDENTIALS(login_data.username),
                details={"username": login_data.username}
            )
        
        # Check if user is active
        if not user.is_active:
            raise BadRequestAPIError(
                message="Account is not active",
                msg=AUTH_ACCOUNT_INACTIVE,
                details={"username": login_data.username}
            )
        


        
        # Generate tokens
        token_data = {"sub": str(user.id), "username": user.username,"role_id": str(user.role_id),"tenant_id": str(user.tenant_id)}
        access_token = create_access_token(token_data)
        refresh_token = create_access_token(
            token_data, 
            expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        )
        
        # Serialize BEFORE state for audit
        before_dict = serialize_model(user)
        
        # Update user login status
        user.access_token = access_token
        user.refresh_token = refresh_token
        user.last_login_at = datetime.now(timezone.utc)
        user.logout_at = None
        user.is_logged_in = True
        
        await db.commit()
        await db.refresh(user)
        
        # Audit: UPDATE (login)
        try:
            after_dict = serialize_model(user)
            keys = set(before_dict.keys()) | set(after_dict.keys())
            changed_keys = [k for k in keys if before_dict.get(k) != after_dict.get(k)]
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            tenant_id = int(user.tenant_id) if user.tenant_id else None
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=user.id,
                username=user.username,
                entity_name="User",
                entity_pk=str(user.id),
                operation="LOGIN",
                before_json=before_dict,
                after_json=after_dict,
                changed_keys=changed_keys,
                reason="User login",
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        # Get user's module access permissions
        user_modules = await get_user_modules(user.id, db)
        
        # Encrypt module access data
        # encrypted_modules = encrypt_data(user_modules)
            
        # Return response
        return {
            "message": "Login successful",
            "msg": AUTH_LOGIN_SUCCESS(username),
            "data": {
                "user_id": user.id,
                "username": user.username,
                "role_id": user.role_id,  
                "access_token": access_token,
                "refresh_token": refresh_token,
                "module_access": user_modules
            }
        }
        
   
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
                message="INTERNAL_SERVER_ERROR",
                details=f"Failed to process login: {str(e)}",
                status_code=500,
                msg=f"Failed to process login: {str(e)}",
                error_code="INTERNAL_SERVER_ERROR"
            )


async def logout(request, db):
    """
    Logout user by invalidating tokens and updating status
    """
    try:
        # Get user username from request state (set by auth middleware)
        user_payload = request.state.user
        user_username = user_payload.get("username")
        
        if not user_username:
            raise UnauthorizedAPIError(
                message="User not authenticated",
                details={}
            )
                    
        result = await db.execute(select(User).where(User.username == user_username))
        user = result.scalar_one_or_none()
        
        if user:
            # Serialize BEFORE state for audit
            before_dict = serialize_model(user)
            
            # Update logout status
            user.logout_at = datetime.now(timezone.utc)
            user.is_logged_in = False
            user.access_token = None
            user.refresh_token = None
            
            await db.commit()
            await db.refresh(user)
            
            # Audit: UPDATE (logout)
            try:
                after_dict = serialize_model(user)
                keys = set(before_dict.keys()) | set(after_dict.keys())
                changed_keys = [k for k in keys if before_dict.get(k) != after_dict.get(k)]
                request_id = getattr(request.state, 'request_id', None)
                module_id = getattr(request.state, 'module_id', None)
                audit_event_id = getattr(request.state, 'audit_event_id', None)
                tenant_id = int(user.tenant_id) if user.tenant_id else None
                
                await log_change(
                    db,
                    request_id=request_id,
                    tenant_id=tenant_id,
                    user_id=user.id,
                    username=user.username,
                    entity_name="User",
                    entity_pk=str(user.id),
                    operation="LOGOUT",
                    before_json=before_dict,
                    after_json=after_dict,
                    changed_keys=changed_keys,
                    reason="User logout",
                    module_id=module_id,
                    audit_event_id=audit_event_id
                )
            except Exception:
                pass
        
        return {
            "message": "Logout successful",
            "msg": AUTH_LOGOUT_SUCCESS(user_username)
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
                message="INTERNAL_SERVER_ERROR",
                details=f"Failed to fetch sample data: {str(e)}",
                status_code=500,
                error_code="INTERNAL_SERVER_ERROR"
            )


async def change_password(request, request_data: ChangePasswordIn, db):
    try:
        user_payload = request.state.user
        user_id = user_payload.get("sub")
        user_name = user_payload.get("username")
        
        if not user_id:
            raise UnauthorizedAPIError(message="User not authenticated", details={})
        
        old_password = request_data.old_password
        new_password = request_data.new_password

        result = await db.execute(select(User).where(User.id == int(user_id)))
        user = result.scalar_one_or_none()
        # Check if user exists
        if not user:
            raise NotFoundAPIError(
                message="User not found",
                msg=f"User '{user_name}' attempted to change password but user not found",
                details={"user_name": user_name}
            )
        
        # Verify old password matches existing password
        if not user.password or not verify_password(old_password, user.password):
            raise BadRequestAPIError(
                message="Old password is incorrect",
                msg=f"User '{user_name}' clicked 'Change Password' but entered incorrect old password",
                details={"user_name": user_name}
            )
        
        # Check that new password is different from old password
        if old_password == new_password:
            raise BadRequestAPIError(
                message="New password cannot be the same as old password",
                msg=f"User '{user_name}' clicked 'Change Password' but new password is same as old password",
                details={"user_name": user_name}
            )

        before_dict = serialize_model(user)

        user.password = get_password_hash(request_data.new_password)
        user.access_token = None
        user.refresh_token = None
        user.is_logged_in = False
        user.updated_at = datetime.now(timezone.utc)

        await db.commit()
        await db.refresh(user)

        try:
            after_dict = serialize_model(user)
            keys = set(before_dict.keys()) | set(after_dict.keys())
            changed_keys = [k for k in keys if before_dict.get(k) != after_dict.get(k)]
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            tenant_id = int(user.tenant_id) if user.tenant_id else None

            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=user.id,
                username=user.username,
                entity_name="User",
                entity_pk=str(user.id),
                operation="CHANGE_PASSWORD",
                before_json=before_dict,
                after_json=after_dict,
                changed_keys=changed_keys,
                reason="User changed password",
                module_id=module_id,
                audit_event_id=audit_event_id,
            )
        except Exception:
            pass

        return {
            "message": "Password changed successfully",
            "msg": AUTH_PASSWORD_CHANGED(username=user_name),
            "user_name": user_name
        }
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to change password: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR",
            msg=f"Failed to change password: {str(e)}"
        )


async def forgot_password(request, request_data: ForgotPasswordIn, db):
    try:
        result = await db.execute(select(User).where(User.username == request_data.username))
        user = result.scalar_one_or_none()

        # Check if user exists
        if not user:
            return {
                "message": "User not found in the system",
                "msg": f"User '{request_data.username}' not found in the system",
                "user_name": request_data.username
            }

        before_dict = serialize_model(user)

        user.password = get_password_hash(request_data.new_password)
        user.access_token = None
        user.refresh_token = None
        user.is_logged_in = False
        user.updated_at = datetime.now(timezone.utc)

        await db.commit()
        await db.refresh(user)

        try:
            after_dict = serialize_model(user)
            keys = set(before_dict.keys()) | set(after_dict.keys())
            changed_keys = [k for k in keys if before_dict.get(k) != after_dict.get(k)]
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            tenant_id = int(user.tenant_id) if user.tenant_id else None

            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=user.id,
                username=user.username,
                entity_name="User",
                entity_pk=str(user.id),
                operation="CHANGE_PASSWORD",
                before_json=before_dict,
                after_json=after_dict,
                changed_keys=changed_keys,
                reason="User changed password",
                module_id=module_id,
                audit_event_id=audit_event_id,
            )
        except Exception:
            pass


        return {
            "message": "Your password has been reset successfully. You can now log in using your new password",
            "msg": AUTH_PASSWORD_RESET_INITIATED(username=request_data.username),
            "data": {
                "expires_in_hours": 24
            }
        }
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
            raise e
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to initiate forgot password: {str(e)}",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR",
            msg=f"Failed to initiate forgot password: {str(e)}"
            )


# async def reset_password(request, request_data: ResetPasswordIn, db):
#     try:
#         decoded = verify_password_reset_token(request_data.token)
#         username = decoded.get("username")

#         result = await db.execute(select(User).where(User.username == username))
#         user = result.scalar_one_or_none()
#         if not user:
#             raise BadRequestAPIError(message="Invalid password reset token", details={})

#         before_dict = serialize_model(user)

#         user.password = get_password_hash(request_data.new_password)
#         user.access_token = None
#         user.refresh_token = None
#         user.is_logged_in = False
#         user.updated_at = datetime.now(timezone.utc)

#         await db.commit()
#         await db.refresh(user)

#         try:
#             after_dict = serialize_model(user)
#             keys = set(before_dict.keys()) | set(after_dict.keys())
#             changed_keys = [k for k in keys if before_dict.get(k) != after_dict.get(k)]
#             request_id = getattr(request.state, 'request_id', None)
#             module_id = getattr(request.state, 'module_id', None)
#             audit_event_id = getattr(request.state, 'audit_event_id', None)
#             tenant_id = int(user.tenant_id) if user.tenant_id else None

#             await log_change(
#                 db,
#                 request_id=request_id,
#                 tenant_id=tenant_id,
#                 user_id=user.id,
#                 username=user.username,
#                 entity_name="User",
#                 entity_pk=str(user.id),
#                 operation="RESET_PASSWORD",
#                 before_json=before_dict,
#                 after_json=after_dict,
#                 changed_keys=changed_keys,
#                 reason="User reset password",
#                 module_id=module_id,
#                 audit_event_id=audit_event_id,
#             )
#         except Exception:
#             pass

#         return {
#             "message": "Password reset successfully",
#             "msg": "Password reset successfully"
#         }
#     except Exception as e:
#         traceback.print_exc()
#         await db.rollback()
#         if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError, APIError)):
#             raise e
#         raise APIError(
#             message="INTERNAL_SERVER_ERROR",
#             details=f"Failed to reset password: {str(e)}",
#             status_code=500,
#             error_code="INTERNAL_SERVER_ERROR",
#         )


async def refresh_token(request, request_data: RefreshTokenIn, db):
    """
    Refresh access token using refresh token
    """
    try:
        # Decode the refresh token to get user id
        try:
            payload = jwt.decode(
                request_data.refresh_token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM]
            )
            user_id = payload.get("sub")
            if not user_id:
                raise UnauthorizedAPIError(
                    message="Invalid refresh token",
                    details={}
                )
        except JWTError:
            raise UnauthorizedAPIError(
                message="Invalid or expired refresh token",
                details={}
            )
        
        # Find user by id and verify refresh token
        result = await db.execute(
            select(User).where(
                User.id == int(user_id),
                User.refresh_token == request_data.refresh_token
            )
        )
        user = result.scalar_one_or_none()
        
        if not user or not user.refresh_token:
            raise UnauthorizedAPIError(
                message="Invalid authentication token",
                details={"user_id": user_id}
            )
        
        # Check if user is active
        if not user.is_active:
            raise UnauthorizedAPIError(
                message="Account is not active",
                details={"username": user.username}
            )
        
        # Serialize BEFORE state for audit
        before_dict = serialize_model(user)
        
        # Generate new access token
        token_data = {"sub": str(user.id), "username": user.username, "role_id": str(user.role_id), "tenant_id": str(user.tenant_id)}
        new_access_token = create_access_token(token_data)
        
        # Update access token in database
        user.access_token = new_access_token
        user.login_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(user)
        
        # Audit: UPDATE (token refresh)
        try:
            after_dict = serialize_model(user)
            keys = set(before_dict.keys()) | set(after_dict.keys())
            changed_keys = [k for k in keys if before_dict.get(k) != after_dict.get(k)]
            request_id = getattr(request.state, 'request_id', None)
            module_id = getattr(request.state, 'module_id', None)
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            tenant_id = int(user.tenant_id) if user.tenant_id else None
            
            await log_change(
                db,
                request_id=request_id,
                tenant_id=tenant_id,
                user_id=user.id,
                username=user.username,
                entity_name="User",
                entity_pk=str(user.id),
                operation="TOKEN_REFRESH",
                before_json=before_dict,
                after_json=after_dict,
                changed_keys=changed_keys,
                reason="Token refresh",
                module_id=module_id,
                audit_event_id=audit_event_id
            )
        except Exception:
            pass
        
        return {
            "message": "Token refreshed successfully",
            "msg": AUTH_TOKEN_REFRESH_SUCCESS,
            "data": {
                "access_token": new_access_token,
                "refresh_token": request_data.refresh_token,
                "token_type": "bearer"
            }
        }
        
    except Exception as e:
        traceback.print_exc()
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
                message="INTERNAL_SERVER_ERROR",
                details=f"Failed to fetch sample data: {str(e)}",
                status_code=500,
                error_code="INTERNAL_SERVER_ERROR"
            )
    
    