import traceback
import json
import asyncio
from datetime import datetime, timezone
from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware

from V1.utils.error_handler import format_error_response
from V1.utils.logger import log_error

class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Middleware to catch and handle all unhandled exceptions"""
    
    async def dispatch(self, request: Request, call_next):
        # Skip detailed error handling for non-API paths to improve performance
        path = request.url.path
        is_api_path = path.startswith('/api/')
        
        # Fast path for static files, docs, and non-API paths
        if path.startswith(('/static/', '/favicon.ico', '/docs', '/openapi.json', '/redoc')) or not is_api_path:
            try:
                return await call_next(request)
            except Exception:
                # For non-API paths, return a simple 500 error without the overhead
                return Response(
                    content="Internal server error",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    media_type="text/plain"
                )
        
        # Full error handling for API paths
        try:
            return await call_next(request)
        except Exception as exc:
            # This will catch any exceptions not handled by the exception handlers
            error_response = format_error_response(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                message="Internal server error",
                error_code="INTERNAL_SERVER_ERROR",
                path=request.url.path
            )
            
            # Log the error asynchronously to avoid blocking the response
            asyncio.create_task(self._log_error_async(request, exc))
            
            # Return a JSON response immediately
            return Response(
                content=json.dumps(error_response),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                media_type="application/json"
            )
    
    async def _log_error_async(self, request, exc):
        """Log errors asynchronously to avoid blocking the response"""
        try:
            # Use a timeout to prevent logging from becoming a bottleneck
            await asyncio.wait_for(
                asyncio.to_thread(
                    log_error,
                    request=request,
                    error=exc,
                    stack_trace=traceback.format_exc(),
                    endpoint=request.url.path
                ),
                timeout=0.5
            )
        except (asyncio.TimeoutError, Exception):
            # Silently fail if logging fails - don't impact the user experience
            pass
