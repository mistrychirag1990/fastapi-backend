from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
from pydantic import model_validator, field_validator
from enum import Enum

from pydantic.v1 import NoneBytes


############################## Vehicle Schemas ##############################

class VehicleBase(BaseModel):
    """Base vehicle schema"""
   
    vehicle_no: Optional[str] = None
    customer_id: Optional[int] = None
    vehicle_type: Optional[str] = None
    last_known_tare_weight: Optional[float] = None
    last_tare_date:str| datetime |NoneBytes = None
    is_blacklisted: Optional[bool] = None
    is_active: Optional[bool] = None
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class VehicleIn(VehicleBase):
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
                "vehicle_no": "MH12AB1234",
                "customer_id": 1,
                "vehicle_type": "Truck",
                "last_known_tare_weight": 5000.0,
                "last_tare_date": "2024-12-10T10:00:00",
                "is_blacklisted": False,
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
        """Convert to VehicleBase with auto-set timestamps for new vehicle creation"""
        current_time = datetime.now(timezone.utc)
        return {
            **self.model_dump(exclude_none=False, exclude={"created_at", "updated_at"}),
            'created_at': current_time,
            'updated_at': current_time
        }
    
    def update_existing(self) -> dict:
        """Get update dict with auto-set update timestamp"""
        update_data = self.model_dump(exclude={'created_at', 'updated_at', 'tenant_id'}, exclude_none=True)
        update_data['updated_at'] = datetime.now(timezone.utc)
        return update_data


class VehicleOut(VehicleBase):
    """Schema for vehicle output"""
    id: int
    created_at: datetime | str
    updated_at: datetime | str
    tenant_id: int
    customer_name: str | None = None
    msg: Optional[str] = None
    last_tare_date: datetime | str | None = None
    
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
    
    @field_validator('last_tare_date')
    @classmethod
    def format_last_tare_date(cls, v: datetime | str | None) -> str | None:
        if v is None:
            return None
        if isinstance(v, datetime):
            return v.strftime('%m/%d/%Y')
        return v
    
    @field_validator('vehicle_no')
    @classmethod
    def format_vehicle_no(cls, v: str | None) -> str | None:
        if v is None:
            return None
        # Remove all spaces and convert to uppercase first
        cleaned = v.replace(' ', '').upper()
        
        # Format vehicle number with spaces
        # Pattern: XX XX XXXX (e.g., GJ 05 BC 1254)
        if len(cleaned) >= 10:
            # First 2 chars (state code)
            part1 = cleaned[:2]
            # Next 2 chars (district code)
            part2 = cleaned[2:4]
            # Next 2 chars (series)
            part3 = cleaned[4:6]
            # Remaining chars (number)
            part4 = cleaned[6:]
            formatted = f"{part1} {part2} {part3} {part4}"
        elif len(cleaned) >= 6:
            # For shorter formats like AS02DA3411 -> AS 02 DA 3411
            part1 = cleaned[:2]
            part2 = cleaned[2:4]
            part3 = cleaned[4:6]
            part4 = cleaned[6:]
            formatted = f"{part1} {part2} {part3} {part4}"
        else:
            # If too short, return as is
            formatted = cleaned
        
        return formatted

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class VehicleSortField(str, Enum):
    UPDATED_AT = "updated_at"
    ID = "id"
    VEHICLE_NO = "vehicle_no"
    CUSTOMER_ID = "customer_id"
    VEHICLE_TYPE = "vehicle_type"
    

class VehicleListOut(BaseModel):
    """Data structure for vehicle list"""
    vehicles: list[VehicleOut]
    total: int
    skip: int
    limit: int
    sort_by: VehicleSortField
    ascending: bool
    msg: Optional[str] = None


############################## Vehicle Tare History Schemas ##############################

class VehicleTareHistoryBase(BaseModel):
    """Base vehicle tare history schema"""
    tenant_id: Optional[int] = Field(default=None, exclude=True)
    vehicle_id: Optional[int] = None
    tare_weight: Optional[float] = None
    recorded_at: Optional[datetime] = None
    recorded_by_user_id: Optional[int] = Field(default=None, exclude=True)
    source: Optional[str] = None  # manual, indicator, import

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class VehicleTareHistoryIn(VehicleTareHistoryBase):
    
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
                "vehicle_id": 1,
                "tare_weight": 5000.0,
                "recorded_at": "2024-12-10T10:00:00",
                "source": "manual"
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


class VehicleTareHistoryOut(VehicleTareHistoryBase):
    """Schema for vehicle tare history output"""
    id: int
    tenant_id: int
    recorded_by_user_id: int
    
    @field_validator('recorded_at')
    @classmethod
    def format_recorded_at(cls, v: datetime | str | None) -> str | None:
        if v is None:
            return None
        if isinstance(v, datetime):
            return v.strftime('%m/%d/%Y %I:%M %p')
        return v

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class VehicleTareHistoryListData(BaseModel):
    """Data structure for vehicle tare history list"""
    history: list[VehicleTareHistoryOut]
    total: int
    skip: int
    limit: int
