from pydantic import BaseModel, Field, model_validator, field_validator
from typing import Optional, List
from datetime import datetime, timezone
from enum import Enum
from zoneinfo import ZoneInfo
import os
from pathlib import Path


class CCTVSettingsBase(BaseModel):
    """
    Base schema for CCTV Settings with common attributes
    """
   
    stream: Optional[str] = Field(default="main", max_length=255)
    channel: Optional[int] = Field(None)
    name: Optional[str] = Field(None, max_length=255)
    ip: Optional[str] = Field(None, max_length=255)
    port: Optional[str] = Field(None, max_length=255)
    path: Optional[str] = Field(None, max_length=255)
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        
        @staticmethod
        def json_schema_extra(schema: dict, _):
            schema.pop("required", None)
            for prop in schema.get("properties", {}).values():
                prop.pop("title", None)
            schema["example"] = {
                
                "stream": "main",
                "channel": 1,
                "name": "Camera 1",
                "ip": "192.168.1.100",
                "port": "8080",
                "path": "/path/to/stream"  # Works on both Windows and Linux
            }


class CCTVSettingsIn(CCTVSettingsBase):
    """
    Schema for creating / updating CCTV Settings
    """
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        
        @staticmethod
        def json_schema_extra(schema: dict, _):
            schema.pop("required", None)
            for prop in schema.get("properties", {}).values():
                prop.pop("title", None)
            schema["example"] = {
                
                "stream": "main",
                "channel": 1,
                "name": "Camera 1",
                "ip": "192.168.1.100",
                "port": "8080",
                "path": "C:\\path\\to\\stream"  # Will be normalized to "/path/to/stream"
               
            }
            
    @model_validator(mode='before')
    @classmethod
    def convert_empty_strings_to_none(cls, data):
        """Convert empty strings to None for all string fields"""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and value.strip() == "":
                    data[key] = None
                # Normalize path field for cross-platform compatibility
                elif key == 'path' and isinstance(value, str) and value.strip():
                    data[key] = cls._normalize_path(value)
        return data
    
    @staticmethod
    def _normalize_path(path: str) -> str:
        """Normalize path to work cross-platform (Windows/Linux)"""
        if not path:
            return path
        
        # Convert to Path object for cross-platform handling
        path_obj = Path(path)
        
        # Convert back to string with forward slashes for consistency
        # This ensures paths work in both Windows and Linux
        return str(path_obj).replace('\\', '/')

    def create_new(self) -> dict:
        """Convert to CCTVSettingsBase with auto-set timestamps for new creation"""
        current_time = datetime.now(timezone.utc)
        print("current time", current_time)
        # Create a dictionary with all fields including timestamps
        return {
            **self.model_dump(exclude_none=False),
            'created_at': current_time,
            'updated_at': current_time
        }
    
    def update_existing(self) -> dict:
        """Get update dict with auto-set update timestamp"""
        update_data = self.model_dump(exclude={'created_at', 'updated_at'}, exclude_none=True)
        update_data['updated_at'] = datetime.now(timezone.utc)
        return update_data


class CCTVSettingsOut(CCTVSettingsBase):
    """
    Schema for CCTV Settings response
    """
    id: int
    created_at: datetime | str
    updated_at: datetime | str
    msg: Optional[str] = None
    
    @field_validator('created_at')
    @classmethod
    def format_created_at(cls, v: datetime | str) -> str:
        if isinstance(v, datetime):
            # Convert UTC to Asia/Kolkata
            if v.tzinfo is None:
                v = v.replace(tzinfo=timezone.utc)
            v = v.astimezone(ZoneInfo('Asia/Kolkata'))
            return v.strftime('%d-%b-%Y %H:%M')
        return v
    
    @field_validator('updated_at')
    @classmethod
    def format_updated_at(cls, v: datetime | str) -> str:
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
        json_schema_extra = {"by_alias": True}


class CCTVSettingsSortField(str, Enum):
    UPDATED_AT = "updated_at"
    ID = "id"
    TENANT_ID = "tenant_id"
    STREAM = "stream"
    CHANNEL = "channel"
    NAME = "name"
    IP = "ip"
    PORT = "port"
    USER = "user"
    
    
class CCTVSettingsListOut(BaseModel):
    cctv_settings: List[CCTVSettingsOut]
    total: int
    skip: int
    limit: int
    sort_by: CCTVSettingsSortField
    ascending: bool
    msg: Optional[str] = None
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}