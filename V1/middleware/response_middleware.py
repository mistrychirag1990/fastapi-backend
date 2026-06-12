import json
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.middleware.base import BaseHTTPMiddleware
from datetime import datetime, timezone

class ResponseFormatterMiddleware(BaseHTTPMiddleware):
    """
    Middleware to standardize successful responses to have the format:
    {
        "status": 1,
        "data": [...] or {...}
    }
    
    Error responses are already handled by the ErrorHandlingMiddleware.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Call the next middleware/endpoint
        response = await call_next(request)
        
        # Only process successful JSON responses from API paths
        content_type = response.headers.get("content-type", "") or ""
        if (200 <= response.status_code < 300 and 
            content_type.lower().startswith("application/json") and
            request.url.path.startswith('/api/') and
            not request.url.path.startswith(('/api/docs', '/api/openapi.json', '/api/redoc'))):
            
            # Create a custom response with our wrapper
            # This avoids having to read the entire response body
            original_response_getter = response.body_iterator
            
            async def wrapped_body():
                # Get all chunks from the original response
                chunks = []
                async for chunk in original_response_getter:
                    chunks.append(chunk)
                
                if not chunks:
                    # Empty response
                    yield b'{"status":1,"data":null}'
                    return
                
                # Combine all chunks
                body = b''.join(chunks)
                
                try:
                    # Parse the JSON
                    data = json.loads(body)
                    
                    # Check if already formatted
                    if isinstance(data, dict) and "status" in data and "data" in data:
                        # Already formatted, return as is
                        yield body
                        return
                    
                    # Format the response
                    formatted = json.dumps({"status": 1, "data": data}).encode('utf-8')
                    yield formatted
                    
                except (json.JSONDecodeError, Exception):
                    # If any error, return original body
                    yield body
            
            # Create a new streaming response with the wrapped body
            # This avoids issues with Content-Length
            new_response = StreamingResponse(
                content=wrapped_body(),
                status_code=response.status_code,
                media_type="application/json"
            )
            
            # Copy headers except Content-Length which will be set automatically
            for name, value in response.headers.items():
                if name.lower() != "content-length":
                    new_response.headers[name] = value
            
            return new_response
        
        # For all other responses, return as is
        return response
