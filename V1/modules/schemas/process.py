from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone
from pydantic import model_validator, field_validator
from enum import Enum
from zoneinfo import ZoneInfo


############################## ProcessWeight Schemas ##############################

class ProcessWeightBase(BaseModel):
    """Base process weight schema"""
    device_id: Optional[int] = None
    gross_weight: Optional[float] = None
    tare_weight: Optional[float] = None
    net_weight: Optional[float] = None
    uom: Optional[str] = None
    capture_time: Optional[datetime | str] = None
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class ProcessWeightIn(ProcessWeightBase):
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
                "device_id": 1,
                "gross_weight": 1000.5,
                "tare_weight": 200.0,
                "net_weight": 800.5,
                "uom": "kg",
                "capture_time": "14-Nov-2025 17:22"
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
        """Convert to dict with auto-set timestamps for new weight creation"""
        current_time = datetime.now(timezone.utc)
        return {
            **self.model_dump(exclude_none=False, exclude={"created_at", "updated_at", "tenant_id", "process_detail_id"}),
            'created_at': current_time,
            'updated_at': current_time
        }
    
    def update_existing(self) -> dict:
        """Get update dict with auto-set update timestamp"""
        update_data = self.model_dump(exclude={'created_at', 'updated_at', 'tenant_id', 'process_detail_id'}, exclude_none=True)
        update_data['updated_at'] = datetime.now(timezone.utc)
        return update_data


class ProcessWeightOut(ProcessWeightBase):
    """Schema for process weight output"""
    id: int
    tenant_id: int
    process_detail_id: int
    capture_time: Optional[datetime | str] = None
    created_at: datetime | str
    updated_at: datetime | str
    balance_id: str
    sr_no: str | None = None
    gross_weight: float | str | None = None
    tare_weight: float | str | None = None
    net_weight: float | str | None = None
    
    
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
    
    @field_validator('capture_time')
    @classmethod
    def format_capture_time(cls, v: datetime | str) -> str:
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


############################## ProcessDetail Schemas ##############################

class ProcessDetailBase(BaseModel):
    """Base process detail schema"""
    vehicle_id: Optional[int] = None
    material_id: Optional[int] = None
    driver_id: Optional[int] = None
    customer_id: Optional[int] = None
    quantity: Optional[float] = None
    remarks: Optional[str] = None
    process_weights: List[ProcessWeightIn] = []
    process_attachment: Optional[List[str]] = None
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class ProcessDetailIn(ProcessDetailBase):
    process_weights: List[ProcessWeightIn] = []
    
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
                "vehicle_id": 1,
                "material_id": 1,
                "driver_id": 1,
                "customer_id": 1,
                "quantity": 500.0,
                "remarks": "Test process",
                "process_attachment": ["attachment1.jpg", "attachment2.jpg"],
                "process_weights": [
                    {
                        "device_id": 1,
                        "gross_weight": 1000.5,
                        "tare_weight": 200.0,
                        "net_weight": 800.5,
                        "uom": "kg",
                        "capture_time": "14-Nov-2025 17:22"
                    }
                ]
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
        """Convert to dict with auto-set timestamps for new process detail creation"""
        current_time = datetime.now(timezone.utc)
        return {
            **self.model_dump(exclude_none=False, exclude={"created_at", "updated_at", "tenant_id", "process_weights", "process_attachment"}),
            'created_at': current_time,
            'updated_at': current_time
        }
    
    def update_existing(self) -> dict:
        """Get update dict with auto-set update timestamp"""
        update_data = self.model_dump(exclude={'created_at', 'updated_at', 'tenant_id', 'process_weights', 'process_attachment'}, exclude_none=False)
        update_data['updated_at'] = datetime.now(timezone.utc)
        return update_data


class ProcessDetailOut(ProcessDetailBase):
    """Schema for process detail output"""
    id: int
    tenant_id: int
    process_weights: List[ProcessWeightOut] = []
    vehicle_no: str | None = None
    created_at: datetime | str
    updated_at: datetime | str
    sr_no: str | None = None
    msg: str | None = None

    created_by_username: str | None = None

    vehicle_type: str | None = None
    material_code: str | None = None
    material_name: str | None = None
    driver_code: str | None = None
    driver_name: str | None = None
    customer_code: str | None = None
    customer_name: str | None = None   
    process_attachment: List[str] | None = None
    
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


class ProcessDetailListData(BaseModel):
    """Data structure for process detail list"""
    process_details: list[ProcessDetailOut]
    total: int
    skip: int
    limit: int
    msg: str | None = None


class ProcessDetailSortField(str, Enum):
    """Enum for process detail sorting fields"""
    ID = "id"
    SR_NO = "sr_no"
    CREATED_BY_USERNAME = "created_by_username"
    VEHICLE_NO = "vehicle_no"
    MATERIAL_ID = "material_id"
    MATERIAL_NAME = "material_name"
    DRIVER_ID = "driver_id"
    DRIVER_NAME = "driver_name"
    CUSTOMER_ID = "customer_id"
    CUSTOMER_NAME = "customer_name"
    QUANTITY = "quantity"
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"


############################## CustomPrefix Schemas ##############################

class CustomPrefixBase(BaseModel):
    """Base custom prefix schema"""
    prefix: str
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class CustomPrefixIn(CustomPrefixBase):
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
                "prefix": "TCK-D"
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
        """Convert to dict with auto-set timestamps for new custom prefix creation"""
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


class CustomPrefixOut(CustomPrefixBase):
    """Schema for custom prefix output"""
    id: int
    tenant_id: int
    created_at: datetime | str
    updated_at: datetime | str
    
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


class CustomPrefixListData(BaseModel):
    """Data structure for custom prefix list"""
    custom_prefixes: list[CustomPrefixOut]
    total: int
    skip: int
    limit: int
    msg: str | None = None
