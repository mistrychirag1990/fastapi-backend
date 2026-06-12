import functools
from fastapi import Header, Request
from datetime import datetime, timezone
import traceback
from typing import Callable, Any

from V1.utils.logger import log_error
from V1.utils.error_handler import APIError, format_error_response,UnauthorizedAPIError
from V1.utils.utility_funcations import get_user_modules
from V1.utils.db import get_db,AsyncSessionLocal


def swagger_module_permission_headers(
    module_id: str = Header(..., alias="X-Module-Id"),
    permission_id: str = Header(..., alias="X-Permission-Id"),
) -> None:
    return None

def api_error_handler(func: Callable) -> Callable:
    """
    Decorator to catch and standardize errors from API endpoints.
    
    This decorator ensures that all errors are converted to a consistent
    format, whether they are raised by pydantic validation, internal functions,
    or manually raised exceptions.
    
    Usage:
        @router.get("/endpoint")
        @api_error_handler
        async def my_endpoint():
            # Your code here
    """
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        # Find the request object in args or kwargs
        request = next((arg for arg in args if isinstance(arg, Request)), 
                     kwargs.get('request'))
        
        try:
            # Call the original function
            return await func(*args, **kwargs)
        except Exception as e:
            # If it's already an APIError, just re-raise it
            if isinstance(e, APIError):
                raise
            
            # Otherwise, convert it to an APIError with standard format
            error_details = {
                "exception_type": e.__class__.__name__,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            # Add request details if available
            if request:
                error_details.update({
                    "path": request.url.path,
                    "method": request.method,
                    "client_host": request.client.host if request.client else "unknown"
                })
            
            # Log the error
            if request:
                log_error(
                    request=request,
                    error=e,
                    stack_trace=traceback.format_exc(),
                    endpoint=f"{func.__module__}.{func.__name__}"
                )
            
            # Raise a standardized APIError
            raise APIError(
                message=str(e),
                status_code=getattr(e, 'status_code', 500),
                error_code=getattr(e, 'error_code', 'INTERNAL_SERVER_ERROR'),
                details=error_details
            )
    
    return wrapper


##################### ACCESS DECORATOR #####################

def access_control():
    """
    Decorator to enforce role-based access control using module_id and permission_id from headers.
    
    Headers required:
        - X-Module-Id: The module ID to check
        - X-Permission-Id: The permission ID to check
    """
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Find the request object
            request = next((arg for arg in args if isinstance(arg, Request)), kwargs.get("request"))

            if not request:
                raise UnauthorizedAPIError("Request object is required for access control")
            
            # Get module_id and permission_id from headers
            module_id_header = request.headers.get("X-Module-Id")
            permission_id_header = request.headers.get("X-Permission-Id")
            
            if not module_id_header or not permission_id_header:
                raise UnauthorizedAPIError("X-Module-Id and X-Permission-Id headers are required")
            
            try:
                module_id = int(module_id_header)
                permission_id = int(permission_id_header)
            except ValueError:
                raise UnauthorizedAPIError("Invalid module_id or permission_id format")
            
            # Get user_id from request.state.user (set by middleware)
            user_payload = getattr(request.state, "user", None)
            if not user_payload:
                raise UnauthorizedAPIError("User not authenticated")

            user_id = int(user_payload.get("sub"))
            request.state.module_id = module_id
            request.state.permission_id = permission_id
            
         

            # Fetch user's modules & permissions from DB
            async with AsyncSessionLocal() as db:
                try:
                    modules = await get_user_modules(user_id, db)
                except Exception as e:
                    raise UnauthorizedAPIError(f"Failed to fetch user permissions: {str(e)}")
            
            # Find the module by module_id
            module = next((m for m in modules if m.get("module_id") == module_id), None)
            if not module:
                raise UnauthorizedAPIError(f"Access denied: Module not accessible")

            # Check if the specific permission_id is allowed
            allowed = any(
                perm["allowed"] and perm["permission_id"] == permission_id
                for perm in module["permission_allow"]
            )

            if not allowed:
                raise UnauthorizedAPIError(f"Access denied: Permission not granted")

            # Proceed to original function
            return await func(*args, **kwargs)

        return wrapper
    return decorator