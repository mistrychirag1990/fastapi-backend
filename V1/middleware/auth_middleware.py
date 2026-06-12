from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from jose import jwt,exceptions
from V1.utils.db import settings, get_db,AsyncSessionLocal
from jose.exceptions import JWTError
from fastapi.responses import JSONResponse
from V1.utils.error_handler import format_error_response
from V1.utils.logger import log_error
import asyncio
import traceback
from starlette import status
import json
from V1.modules.models.tenants_and_user import User
from sqlalchemy import select

class AuthTokenDecodeMiddleware(BaseHTTPMiddleware):
    """Middleware to decode JWT from Authorization header for API routes only."""
    skip_paths = [
        '/static/', '/favicon.ico', '/docs', '/openapi.json', '/redoc',
        '/api/v1/auth/login',
        '/api/v1/auth/refresh_token',
        '/api/v1/tenants/',
        '/api/v1/modules/',
        '/api/v1/permissions/','/api/v1/users/manual-create-user','/api/v1/auth/forgot-password','/api/v1/auth/reset-password'
    ]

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

    async def dispatch(self, request: Request, call_next):
        """
        Middleware dispatch function that handles JWT token validation.
        """
        # Skip auth for OPTIONS requests (CORS preflight)
        if request.method == "OPTIONS":
            return await call_next(request)

        # Skip auth for static files and documentation paths
        path = request.url.path
        if any(path.startswith(prefix) for prefix in self.skip_paths):
            return await call_next(request)

        # Skip auth for non-API paths
        if not path.startswith("/api/"):
            return await call_next(request)

        # Get token from Authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"status": 0, "error": {"message": "Missing or invalid authorization token", "details": {}}},
            )

        token = auth_header.split(" ")[1]
        try:
            # Decode JWT token
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            
            # Check token in Redis (scan all admin:login:* keys)
            # redis_key = f"admin:login:{payload['sub']}"
            # existing_data = await redis.get(redis_key) 
            # if not existing_data:
            #     return JSONResponse(
            #         status_code=401,
            #         content={"status": 0, "error": {"message": "Invalid User", "details": {}}},
            #     )
            # else:
            #     existing_data = json.loads(existing_data)
            #     if existing_data["access_token"] != token:
            #         return JSONResponse(
            #             status_code=401,
            #             content={"status": 0, "error": {"message": "Invalid Authentication Token", "details": {}}},
            #         )  
            
            user_name = payload.get("username")

            # Query DB for user
            async with AsyncSessionLocal() as db:
                result = await db.execute(select(User).where(User.username == user_name))
                user = result.scalar_one_or_none()

                if not user:
                    return JSONResponse(
                        status_code=401,
                        content={"status": 0, "error": {"message": "Invalid User", "details": {}}},
                    )

                # Check if user status is active
                if not user.is_active:
                    return JSONResponse(
                        status_code=403,
                        content={"status": 0, "error": {"message": "User account is not active. Please contact administrator.", "details": {}}},
                    )

                # Verify token matches user's access_token in DB
                if not user.access_token or user.access_token != token:
                    return JSONResponse(
                        status_code=401,
                        content={"status": 0, "error": {"message": "Invalid Authentication Token", "details": {}}},
                    )


            # Store user data in request state
            request.state.user = payload
            return await call_next(request)

        except exceptions.ExpiredSignatureError:
            # Handle expired token specifically
            return JSONResponse(
                status_code=401,
                content={
                    "status": 0, 
                    "error": {
                        "message": "Authentication token has expired, please refresh your token",
                        "code": "TOKEN_EXPIRED",
                        "details": {}
                    }
                },
            )
        except exceptions.JWTError as e:
            # Handle invalid token
            return JSONResponse(
                status_code=401,
                content={
                    "status": 0, 
                    "error": {
                        "message": f"Invalid authentication token: {str(e)}",
                        "code": "INVALID_TOKEN",
                        "details": {}
                    }
                },
            )
        except Exception as e:
            # Log unexpected errors asynchronously to avoid blocking the response
            try:
                req_id = getattr(request.state, 'request_id', request.headers.get('X-Request-ID', 'no-id'))
                req_path = request.url.path
                asyncio.create_task(
                    asyncio.wait_for(
                        asyncio.to_thread(
                            log_error,
                            request=request,
                            error=e,
                            stack_trace=traceback.format_exc(),
                            endpoint=req_path
                        ),
                        timeout=0.5
                    )
                )
            except Exception:
                pass
            return JSONResponse(
                status_code=500,
                content={
                    "status": 0,
                    "error": {
                        "message": "Authentication error",
                        "code": "AUTH_ERROR",
                        "details": {}
                    }
                },
            )
