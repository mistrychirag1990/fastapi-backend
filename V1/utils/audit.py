from __future__ import annotations
from typing import Any, Dict, Iterable, Optional
from datetime import datetime, timezone
from decimal import Decimal
import json

from sqlalchemy import inspect as sqlalchemy_inspect
from sqlalchemy.ext.asyncio import AsyncSession

from V1.modules.models.audit import AuditEvent, DataChange
from fastapi import Request, Response
from fastapi.responses import JSONResponse

SENSITIVE_KEYS = {"password", "access_token", "refresh_token", "secret", "authorization", "x-api-key"}


def _mask_value(value: Any) -> Any:
    try:
        if value is None:
            return None
        if isinstance(value, (int, float, bool)):
            return value
        if isinstance(value, (list, tuple)):
            return [ _mask_value(v) for v in value ]
        if isinstance(value, dict):
            return mask_sensitive(value)
        # strings or others
        s = str(value)
        return "***" if len(s) > 0 else s
    except Exception:
        return "***"


def mask_sensitive(data: Any) -> Any:
    """Mask sensitive fields in dict-like structures recursively."""
    try:
        if isinstance(data, dict):
            out = {}
            for k, v in data.items():
                kl = str(k).lower()
                if kl in SENSITIVE_KEYS:
                    out[k] = "***"
                else:
                    out[k] = mask_sensitive(v)
            return out
        elif isinstance(data, (list, tuple)):
            return [mask_sensitive(v) for v in data]
        return data
    except Exception:
        return data


def serialize_model(instance: Any, exclude: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    """Serialize a SQLAlchemy model to a plain dict using column inspection."""
    if instance is None:
        return {}
    exclude = set(exclude or [])
    mapper = sqlalchemy_inspect(instance).mapper
    out: Dict[str, Any] = {}
    for column in mapper.columns:
        name = column.key
        if name in exclude:
            continue
        out[name] = getattr(instance, name)
    return out

def make_json_safe(data: Any) -> Any:
    """Convert all datetimes and Decimals in dict/list to JSON-safe format."""
    if data is None:
        return None
    if isinstance(data, dict):
        return {k: make_json_safe(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [make_json_safe(v) for v in data]
    elif isinstance(data, datetime):
        return data.isoformat()
    elif isinstance(data, Decimal):
        return float(data)
    return data

async def log_audit_event(
    db: AsyncSession,
    *,
    request_id: Optional[str],
    tenant_id: Optional[int],
    user_id: Optional[int],
    username: Optional[str],
    role_id: Optional[int],
    method: Optional[str],
    path: Optional[str],
    query: Optional[str],
    status_code: Optional[int],
    duration_ms: Optional[float],
    ip: Optional[str],
    user_agent: Optional[str],
    request_body: Optional[dict],
    response_body: Optional[dict],
    module_id: Optional[int] = None,
    endpoint_name: Optional[str] = None,
) -> Optional[int]:
    """Log an audit event and return the created audit event ID."""
    event = AuditEvent(
        request_id=request_id,
        occurred_at=datetime.now(timezone.utc),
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
        request_body=mask_sensitive(request_body) if isinstance(request_body, dict) else None,
        response_body=mask_sensitive(response_body) if isinstance(response_body, dict) else None,
        module_id=module_id,
        endpoint_name=endpoint_name,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event.id


async def log_change(
    db: AsyncSession,
    *,
    request_id: Optional[str],
    tenant_id: Optional[int],
    user_id: Optional[int],
    username: Optional[str],
    entity_name: str,
    entity_pk: str,
    operation: str,
    before_json: Optional[Dict[str, Any]],
    after_json: Optional[Dict[str, Any]],
    changed_keys: Optional[Iterable[str]] = None,
    reason: Optional[str] = None,
    module_id: Optional[int] = None,
    audit_event_id: Optional[int] = None,
) -> None:
    """Log a data change and link it to the audit event."""
    change = DataChange(
        request_id=request_id,
        occurred_at=datetime.now(timezone.utc),
        tenant_id=tenant_id,
        user_id=user_id,
        username=username,
        entity_name=entity_name,
        entity_pk=str(entity_pk),
        operation=operation,
        before_json=make_json_safe(before_json) if isinstance(before_json, dict) else None,
        after_json=make_json_safe(after_json) if isinstance(after_json, dict) else None,
        changed_keys=list(changed_keys) if changed_keys is not None else None,
        reason=reason,
        module_id=module_id,
        audit_event_id=audit_event_id,
    )
    db.add(change)
    await db.commit()


# from starlette.requests import Request
# from starlette.responses import Response

async def get_request_body(request: Request):
    """Get request body and cache it in request.state for reuse.
    
    FastAPI/Starlette already handles body caching internally via request.body(),
    so we don't need to manually re-inject it.
    """
    if hasattr(request.state, "_body"):
        return request.state._body

    try:
        body_bytes = await request.body()
        # Parse and cache the body
        if body_bytes:
            try:
                body_dict = json.loads(body_bytes)
                request.state._body = make_json_safe(mask_sensitive(body_dict))
            except json.JSONDecodeError:
                # If it's not valid JSON, store None
                request.state._body = None
        else:
            request.state._body = None
        
        return request.state._body
    except Exception as e:
        # If any error occurs, return None to prevent breaking the request
        return None
    
async def get_response_body(response: Response):
    try:
        if isinstance(response, JSONResponse):
            # JSONResponse.body is the raw bytes
            body_bytes = getattr(response, 'body', None)
            if body_bytes:
                body_dict = json.loads(body_bytes)
                return make_json_safe(mask_sensitive(body_dict))
        return None
    except Exception:
        return None
