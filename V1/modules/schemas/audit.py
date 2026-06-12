from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime, timezone
from pydantic import model_validator, field_validator
from typing import List
from enum import Enum
from zoneinfo import ZoneInfo

################################  audit logs ########################

class EventsortField(str, Enum):
    OCCURRED_AT = "occurred_at"
    ID = "id"
    USERNAME = "username"
    STATUS_CODE = "status_code"
    REQUEST_ID = "request_id"
    METHOD = "method"
    PATH = "path"
    IS_USER_ACTIVITY = "is_user_activity"
    DESCRIPTION = "description"
    
class DataChangeOut(BaseModel):
    """
    Schema for DataChange output
    """
    id: int
    request_id: Optional[str] = None
    occurred_at: Optional[datetime | str] = None
    tenant_id: Optional[int] = None
    user_id: Optional[int] = None
    audit_event_id: Optional[int] = None
    username: Optional[str] = None
    entity_name: Optional[str] = None
    entity_pk: Optional[str] = None
    operation: Optional[str] = None
    before_json: Optional[dict] = None
    after_json: Optional[dict] = None
    changed_keys: Optional[List[str]] = None
    reason: Optional[str] = None
    module_id: Optional[int] = None
    
    @field_validator('occurred_at')
    @classmethod
    def format_occurred_at(cls, v: datetime | str) -> str:
        if isinstance(v, datetime):
            # Convert UTC to Asia/Kolkata
            if v.tzinfo is None:
                v = v.replace(tzinfo=timezone.utc)
            v = v.astimezone(ZoneInfo('Asia/Kolkata'))
            return v.strftime('%d-%b-%Y %H:%M')
        return v
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        
class AuditEventOut(BaseModel):
    """
    Schema for AuditEvent output
    """
    id: int
    request_id: Optional[str] = None
    occurred_at: Optional[datetime | str] = None
    tenant_id: Optional[int] = None
    user_id: Optional[int] = None
    username: Optional[str] = None
    role_id: Optional[int] = None
    method: Optional[str] = None
    path: Optional[str] = None
    query: Optional[str] = None
    status_code: Optional[int] = None
    duration_ms: Optional[float] = None
    ip: Optional[str] = None
    user_agent: Optional[str] = None
    module_id: Optional[int] = None
    module_name: Optional[str] = None
    endpoint_name: Optional[str] = None
    description: Optional[str] = None
    is_user_activity: Optional[bool] = False
    request_body: Optional[dict] = None
    response_body: Optional[dict] = None
    data_change: Optional[DataChangeOut] = None
     
     
    @field_validator('occurred_at')
    @classmethod
    def format_occurred_at(cls, v: datetime | str) -> str:
        if isinstance(v, datetime):
            # Convert UTC to Asia/Kolkata
            if v.tzinfo is None:
                v = v.replace(tzinfo=timezone.utc)
            v = v.astimezone(ZoneInfo('Asia/Kolkata'))
            return v.strftime('%d-%b-%Y %H:%M')
        return v
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
    
  



class AuditEventListOut(BaseModel):
    """
    Schema for paginated list of audit events
    """
    items: List[AuditEventOut]
    total: int
    skip: Optional[int] = None
    limit: Optional[int] = None
    msg: Optional[str] = None
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True

class DataChangeListOut(BaseModel):
    """
    Schema for paginated list of data changes
    """
    items: List[DataChangeOut]
    total: int
    skip: int
    limit: int
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True