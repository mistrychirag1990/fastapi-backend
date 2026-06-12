from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
from pydantic import model_validator, field_validator


############################## Driver Schemas ##############################

class DriverBase(BaseModel):
    """Base driver schema"""
    driver_code: Optional[str] = None
    name: Optional[str] = None
    mobile: Optional[str] = None
    license_no: Optional[str] = None
    customer_id: Optional[int] = None
    is_active: Optional[bool] = None
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class DriverIn(DriverBase):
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
                "driver_code": "DRV001",
                "name": "John Doe",
                "mobile": "+1234567890",
                "license_no": "DL1234567890",
                "customer_id": 1,
                "is_active": True
            }
            
    @model_validator(mode='before')
    @classmethod
    def convert_empty_strings_to_none(cls, data):
        """Convert empty strings to None for all string fields"""
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and value.strip() == "":
                    data[key] = None
        return data

    def create_new(self) -> dict:
        """Convert to DriverBase with auto-set timestamps for new driver creation"""
        current_time = datetime.now(timezone.utc)
        return {
            **self.model_dump(exclude_none=False, exclude={"created_at", "updated_at", "tenant_id"}),
            'created_at': current_time,
            'updated_at': current_time
        }
    
    def update_existing(self) -> dict:
        """Get update dict with auto-set update timestamp"""
        update_data = self.model_dump(exclude={'created_at', 'updated_at', 'tenant_id'}, exclude_none=True)
        update_data['updated_at'] = datetime.now(timezone.utc)
        return update_data


class DriverOut(DriverBase):
    """Schema for driver output"""
    id: int
    created_at: datetime | str
    updated_at: datetime | str
    tenant_id: int
    customer_code: str | None = None
    customer_name: str | None = None
    msg: str | None = None
    
    @field_validator('created_at')
    @classmethod
    def format_created_at(cls, v: datetime | str) -> str:
        if isinstance(v, datetime):
            return v.strftime('%m/%d/%Y %I:%M %p')
        return v
    
    @field_validator('updated_at')
    @classmethod
    def format_updated_at(cls, v: datetime | str) -> str:
        if isinstance(v, datetime):
            return v.strftime('%m/%d/%Y %I:%M %p')
        return v

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class DriverListData(BaseModel):
    """Data structure for driver list"""
    drivers: list[DriverOut]
    total: int
    skip: int
    limit: int
    msg: str | None = None
