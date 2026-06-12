import time
import asyncio
import uuid
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import StreamingResponse
from V1.utils.logger import log_request
from V1.utils.db import AsyncSessionLocal
from V1.utils.audit import log_audit_event, get_request_body, make_json_safe, mask_sensitive
import json
from V1.modules.models.audit import AuditEvent

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        # Debug: show every request path and method

        if path.startswith(('/static/', '/favicon.ico', '/health')) or path == '/':
            return await call_next(request)
        
        if request.method == 'OPTIONS':
            return await call_next(request)
        
        # Ensure we have a request_id for correlation
        request_id = getattr(request.state, 'request_id', None)
        if not request_id:
            request_id = str(uuid.uuid4())
            request.state.request_id = request_id

        # Capture request body BEFORE calling call_next
        request_body = await get_request_body(request)
        
        # Check for X-User-Activity header to determine if this is a user-initiated action
        # Header value should be 'true' (case-insensitive) to indicate user activity
        user_activity_header = request.headers.get('User_activity', 'false').lower()
        is_user_activity = user_activity_header == 'true'
        
        # Store in request.state for later use
        request.state.is_user_activity = is_user_activity

        # Create preliminary audit event to get audit_event_id for controllers
        audit_event_id = None
        try:
            user = getattr(request.state, 'user', None) or {}
            tenant_id = int(user.get('tenant_id')) if user.get('tenant_id') else None
            user_id = int(user.get('sub')) if user.get('sub') else None
            username = user.get('username')
            role_id = int(user.get('role_id')) if user.get('role_id') else None
            method = request.method
            path_str = str(request.url.path)
            query = str(request.url.query) if request.url.query else None
            ip = request.client.host if request.client else None
            user_agent = request.headers.get('user-agent')
            module_id = getattr(request.state, 'module_id', None)
            is_user_activity = getattr(request.state, 'is_user_activity', False)
            
            # Create preliminary audit event
            async with AsyncSessionLocal() as db:
                from V1.modules.models.audit import AuditEvent
                from datetime import datetime, timezone
                
                event = AuditEvent(
                    request_id=request_id,
                    occurred_at=datetime.now(timezone.utc),
                    tenant_id=tenant_id,
                    user_id=user_id,
                    username=username,
                    role_id=role_id,
                    method=method,
                    path=path_str,
                    query=query,
                    ip=ip,
                    user_agent=user_agent,
                    request_body=mask_sensitive(request_body) if isinstance(request_body, dict) else None,
                    module_id=module_id,
                    is_user_activity=is_user_activity,
                )
                db.add(event)
                await db.commit()
                await db.refresh(event)
                audit_event_id = event.id
                # Store in request.state for controllers to use
                request.state.audit_event_id = audit_event_id
        except Exception as e:
            print(f"[LoggingMiddleware] Error creating preliminary audit event: {e}")

        start_time = time.time()
        response = await call_next(request)
        duration = time.time() - start_time
        status_code = getattr(response, 'status_code', 500)

        # Capture response body - handle both regular responses and streaming responses
        response_body_data = None
        
     
        
        # Check for body_iterator attribute (works for both StreamingResponse and _StreamingResponse)
        if hasattr(response, 'body_iterator'):
            # For streaming responses, we need to intercept the body iterator
            original_body_iterator = response.body_iterator
            response_chunks = []
            
            async def logging_body_iterator():
                async for chunk in original_body_iterator:
                    response_chunks.append(chunk)
                    yield chunk
                
                # After streaming is complete, parse the body for logging
                nonlocal response_body_data
                try:
                    full_body = b''.join(response_chunks)
                    if full_body:
                        response_body_data = json.loads(full_body.decode('utf-8'))
                        # Fire audit logging after we have the complete response
                        asyncio.create_task(self._persist_audit_event(
                            request, response, duration, request_body, response_body_data
                        ))
                        print(f"[LoggingMiddleware] Audit logging task created with response body")
                except Exception as e:
                    print(f"[LoggingMiddleware] Error parsing response body: {e}")
                    # Still log even if body parsing fails
                    asyncio.create_task(self._persist_audit_event(
                        request, response, duration, request_body, None
                    ))
            
            # Replace the body iterator with our logging version
            response.body_iterator = logging_body_iterator()
            
        elif hasattr(response, 'body'):
            # For regular Response objects with body attribute
            try:
                response_body_data = json.loads(response.body) if response.body else None
            except Exception as e:
                pass
            
            # Fire audit logging for non-streaming responses
            asyncio.create_task(self._persist_audit_event(
                request, response, duration, request_body, response_body_data
            ))
        else:
            # Unknown response type, log without body
            asyncio.create_task(self._persist_audit_event(
                request, response, duration, request_body, None
            ))
        
        # Fire and forget: file/S3 access log
        asyncio.create_task(self._log_request(request, response, duration))
        
        return response
    
    async def _log_request(self, request, response, duration):
        """Perform logging asynchronously to avoid blocking the response"""
        try:
            # Use a small timeout to prevent logging from becoming a bottleneck
            await asyncio.wait_for(asyncio.to_thread(log_request, request, response, duration), timeout=0.5)
        except (asyncio.TimeoutError, Exception):
            # Silently fail if logging fails or times out - don't impact the user experience
            pass

    async def _persist_audit_event(
        self, 
        request: Request, 
        response: Response, 
        duration: float,
        request_body: dict = None,
        response_body: dict = None
    ):
        """Persist per-request audit event to the database without blocking the response."""
        try:
            # Gather actor info from request.state.user if present
            payload = getattr(request.state, 'user', None) or {}
            tenant_id = None
            user_id = None
            username = None
            role_id = None
            
            try:
                tenant_id = int(payload.get('tenant_id')) if payload and payload.get('tenant_id') is not None else None
            except Exception:
                tenant_id = None
            try:
                user_id = int(payload.get('sub')) if payload and payload.get('sub') is not None else None
            except Exception:
                user_id = None
            try:
                role_id = int(payload.get('role_id')) if payload and payload.get('role_id') is not None else None
            except Exception:
                role_id = None
                
            username = payload.get('username') if payload else None

            # Basic request/response metadata
            request_id = getattr(request.state, 'request_id', None)
            method = request.method
            path = request.url.path
            query = str(request.url.query) if request.url.query else None
            status_code = getattr(response, 'status_code', None)
            duration_ms = duration * 1000.0
            ip = request.client.host if request.client else None
            user_agent = request.headers.get('user-agent')
            module_id = getattr(request.state, 'module_id', None)

            # Check if this is a user activity (either from header or from msg field for backward compatibility)
            is_user_activity = getattr(request.state, 'is_user_activity', False)
              
            # Update existing audit event with response data
            audit_event_id = getattr(request.state, 'audit_event_id', None)
            async with AsyncSessionLocal() as db:
                if audit_event_id:
                    print("audit_event_id",role_id,user_id,tenant_id)
                    # Update existing audit event
                    from V1.modules.models.audit import AuditEvent
                    from sqlalchemy import select
                    
                    result = await db.execute(select(AuditEvent).where(AuditEvent.id == audit_event_id))
                    event = result.scalar_one_or_none()
                    
                    if event:
                        event.status_code = status_code
                        event.duration_ms = duration_ms
                        event.response_body = mask_sensitive(response_body) if isinstance(response_body, dict) else None
                        event.is_user_activity = is_user_activity
                        
                        # Update module_id if it was set by @access_control decorator
                        if module_id is not None:
                            event.module_id = module_id
                        if isinstance(response_body, str):
                            response_body = json.loads(response_body)
                        
                        # Extract 'msg' field from response_body for description
                        description = None
                        if isinstance(response_body, dict):
                            # Check if msg is at top level
                            if 'msg' in response_body:
                                description = response_body.get('msg')
                            # Check if msg is inside 'data' key (ResponseFormatterMiddleware wraps response)
                            elif 'data' in response_body and isinstance(response_body['data'], dict):
                                description = response_body['data'].get('msg')
                        
                        if description:
                            event.description = description
                        
                        await db.commit()
                else:
                    # Fallback: create new audit event if ID not available
                    await log_audit_event(
                        db,
                        request_id=request_id,
                        tenant_id=tenant_id,
                        user_id=user_id,
                        username=username,
                        role_id=role_id,
                        method=method,
                        path=path,
                        query=query,
                        status_code=status_code,
                        duration_ms=duration_ms,
                        ip=ip,
                        user_agent=user_agent,
                        request_body=request_body,
                        response_body=response_body,
                        module_id=module_id,
                        is_user_activity=is_user_activity,
                        endpoint_name=None,
                    )
                    
        except Exception as e:
            # Never break the request due to audit logging issues
            print(f"[LoggingMiddleware] Audit logging error: {e}")
            pass