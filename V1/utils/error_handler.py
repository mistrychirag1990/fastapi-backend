from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from datetime import datetime, timezone
import traceback
import json
import uuid
from typing import Any, Dict, List, Optional, Union

from V1.utils.logger import log_error

class APIError(Exception):
    """Base exception class for API errors"""
    def __init__(
        self, 
        message: str, 
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: str = "INTERNAL_SERVER_ERROR",
        details: Optional[Dict[str, Any]] = None,
        msg: Optional[str] = None
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details
        self.msg = msg or message
        super().__init__(self.message)


class ValidationAPIError(APIError):
    """Exception for validation errors"""
    def __init__(
        self, 
        message: str = "Validation error", 
        details: Optional[Dict[str, Any]] = None,
        error_code: str = "VALIDATION_ERROR",
        msg: Optional[str] = None
    ):
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code=error_code,
            details=details,
            msg=msg
        )


class NotFoundAPIError(APIError):
    """Exception for resource not found errors"""
    def __init__(
        self, 
        message: str = "Resource not found", 
        details: Optional[Dict[str, Any]] = None,
        error_code: str = "NOT_FOUND",
        msg: Optional[str] = None
    ):
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code=error_code,
            details=details,
            msg=msg
        )


class UnauthorizedAPIError(APIError):
    """Exception for unauthorized access errors"""
    def __init__(
        self, 
        message: str = "Unauthorized access", 
        details: Optional[Dict[str, Any]] = None,
        error_code: str = "UNAUTHORIZED",
        msg: Optional[str] = None
    ):
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code=error_code,
            details=details,
            msg=msg
        )


class ForbiddenAPIError(APIError):
    """Exception for forbidden access errors"""
    def __init__(
        self, 
        message: str = "Forbidden access", 
        details: Optional[Dict[str, Any]] = None,
        error_code: str = "FORBIDDEN",
        msg: Optional[str] = None
    ):
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            error_code=error_code,
            details=details,
            msg=msg
        )


class BadRequestAPIError(APIError):
    """Exception for bad request errors"""
    def __init__(
        self, 
        message: str = "Bad request", 
        details: Optional[Dict[str, Any]] = None,
        error_code: str = "BAD_REQUEST",
        msg: Optional[str] = None
    ):
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code=error_code,
            details=details,
            msg=msg
        )


class ConflictAPIError(APIError):
    """Exception for conflict errors"""
    def __init__(
        self, 
        message: str = "Conflict error", 
        details: Optional[Dict[str, Any]] = None,
        error_code: str = "CONFLICT",
        msg: Optional[str] = None
    ):
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code=error_code,
            details=details,
            msg=msg
        )


def format_error_response(
    status_code: int,
    message: str,
    error_code: str,
    details: Optional[Dict[str, Any]] = None,
    path: Optional[str] = None,
    msg: Optional[str] = None
) -> Dict[str, Any]:
    """Format error response in a consistent structure"""
    response = {
        "status": 0,
        "error": {
            "status_code": status_code,
            "message": message,
            "error_code": error_code,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "path": path,
            "details": details or {}
        }
    }
    # Add msg field for audit trail if provided
    if msg:
        response["msg"] = msg
    return response


def format_validation_error(errors: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Format validation errors into a structured format with correct field and path info."""
    formatted_errors = []
    for error in errors:
        loc = error.get("loc", [])
        field = loc[-1] if loc else None
        field_path = ".".join(str(l) for l in loc)
        formatted_errors.append({
            "field": field,
            "field_path": field_path,
            "message": error.get("msg", ""),
            "error_type": error.get("type", "")
        })
    return {"validation_errors": formatted_errors}


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle FastAPI RequestValidationError (Pydantic validation errors)"""
    errors = exc._errors
    details = format_validation_error(errors)
    
    error_response = format_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Validation error",
        error_code="VALIDATION_ERROR",
        details=details,
        path=request.url.path
    )
    
    # Log the error
    log_error(
        request=request,
        error=exc,
        stack_trace=traceback.format_exc(),
        endpoint=request.url.path
    )
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error_response
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Handle Starlette HTTPException"""
    error_response = format_error_response(
        status_code=exc.status_code,
        message=str(exc.detail),
        error_code=f"HTTP_{exc.status_code}",
        path=request.url.path
    )
    
    # Log the error if it's a server error (5xx)
    if exc.status_code >= 500:
        log_error(
            request=request,
            error=exc,
            stack_trace=traceback.format_exc(),
            endpoint=request.url.path
        )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response
    )


async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
    """Handle custom APIError exceptions"""
    error_response = format_error_response(
        status_code=exc.status_code,
        message=exc.message,
        error_code=exc.error_code,
        details=exc.details,
        path=request.url.path,
        msg=getattr(exc, 'msg', None)
    )
    
    # Log the error if it's a server error (5xx)
    if exc.status_code >= 500:
        log_error(
            request=request,
            error=exc,
            stack_trace=traceback.format_exc(),
            endpoint=request.url.path
        )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response
    )


async def pydantic_validation_handler(request: Request, exc: ValidationError) -> JSONResponse:
    """Handle Pydantic ValidationError outside of request validation"""
    errors = json.loads(exc.json())
    details = format_validation_error(errors)
    
    error_response = format_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Validation error",
        error_code="VALIDATION_ERROR",
        details=details,
        path=request.url.path
    )
    
    # Log the error
    log_error(
        request=request,
        error=exc,
        stack_trace=traceback.format_exc(),
        endpoint=request.url.path
    )
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error_response
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle any unhandled exceptions"""
    error_response = format_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="Internal server error",
        error_code="INTERNAL_SERVER_ERROR",
        path=request.url.path
    )
    
    # Log the error
    log_error(
        request=request,
        error=exc,
        stack_trace=traceback.format_exc(),
        endpoint=request.url.path
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response
    )
