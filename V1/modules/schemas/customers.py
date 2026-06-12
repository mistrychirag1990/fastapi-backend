from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime, timezone
from pydantic import model_validator, field_validator


############################## Customer Schemas ##############################

class CustomerBase(BaseModel):
    """Base customer schema"""
    
    customer_code: Optional[str] = None
    name: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    pincode: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    is_active: Optional[bool] = None
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class CustomerIn(CustomerBase):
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
                "customer_code": "CUST001",
                "name": "ABC Industries",
                "address_line1": "123 Main Street",
                "address_line2": "Suite 100",
                "city": "Los Angeles",
                "state": "California",
                "country": "USA",
                "pincode": "90001",
                "contact_person": "John Doe",
                "contact_phone": "+1234567890",
                "contact_email": "john@abcindustries.com",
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
        """Convert to CustomerBase with auto-set timestamps for new customer creation"""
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


class CustomerOut(CustomerBase):
    """Schema for customer output"""
    id: int
    created_at: datetime | str
    updated_at: datetime | str
    tenant_id: int
    msg: str|None = None
    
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


class CustomerListData(BaseModel):
    """Data structure for customer list"""
    customers: list[CustomerOut]
    total: int
    skip: int
    limit: int
    msg: str|None = None