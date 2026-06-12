from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional,List,Dict
from datetime import datetime, timezone
from pydantic import model_validator, field_validator
from enum import Enum
from zoneinfo import ZoneInfo



class DeviceBase(BaseModel):
    """
    Base schema for Device with common attributes
    """
    balance_id: Optional[str] = None
    machine_no: Optional[str] = None
    make: Optional[str] = None
    model_no: Optional[str] = None
    capacity: Optional[float] = None
    unit: Optional[str] = None
    area: Optional[str] = None
    string_length: Optional[int] = None
    start_index: Optional[int] = None
    end_index: Optional[int] = None
    precision: Optional[float] = None
    division_by: Optional[float] = None
    ip_address: Optional[str] = None
    port: Optional[int] = None
    notes: Optional[str] = None
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)
    minimum_weight: Optional[float] = None
    maximum_weight: Optional[float] = None
    minimum_weight_unit: Optional[str] = None
    maximum_weight_unit: Optional[str] = None
    least_count: Optional[float] = None
    connected_to_wifi: Optional[bool] = None
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    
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
              
                "balance_id": "TB/EQ/606",
                "machine_no": "Device Machine No",
                "make": "Device Make",
                "model_no": "Device Model No",
                "capacity": 100,
                "unit": "kg",
                "area": "Device Area",
                "string_length": 10,
                "start_index": 1,
                "end_index": 10,
                "precision": 2,
                "division_by": 1,
                "ip_address": "Device IP Address",
                "port": 1,
                "minimum_weight": 1,
                "maximum_weight": 100,
                "minimum_weight_unit": "kg",
                "maximum_weight_unit": "kg",
                "least_count": 1,
                "connected_to_wifi": True,
                "notes": "Device Notes",
            }


class DeviceIn(DeviceBase):
    """
    Schema for creating / updating a Device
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
                "balance_id": "TB/EQ/606",
                "machine_no": "Device Machine No",
                "make": "Device Make",
                "model_no": "Device Model No",
                "capacity": 100,
                "unit": "kg",
                "area": "Device Area",
                "string_length": 10,
                "start_index": 1,
                "end_index": 10,
                "precision": 2,
                "division_by": 1,
                "ip_address": "Device IP Address",
                "port": 1,
                "minimum_weight": 1,
                "maximum_weight": 100,
                "minimum_weight_unit": "kg",
                "maximum_weight_unit": "kg",
                "least_count": 1,
                "notes": "Device Notes",
                "connected_to_wifi": True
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
        """Convert to PatientBase with auto-set timestamps for new patient creation"""
        current_time = datetime.now(timezone.utc)
        print("current time",current_time)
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
    
class DeviceOut(DeviceBase):
    """
    Schema for Device response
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

class DeviceSortField(str, Enum):
    UPDATED_AT = "updated_at"
    ID = "id"
    MACHINE_NO = "machine_no"
    BALANCE_ID = "balance_id"
    MODEL_NO = "model_no"
    MAKE = "make"
    IP_ADDRESS = "ip_address"
    PORT = "port"
    
     
class DeviceListOut(BaseModel):
    devices: List[DeviceOut]
    total: int
    skip: int
    limit: int
    sort_by: DeviceSortField
    ascending: bool
    msg: Optional[str] = None
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}
        