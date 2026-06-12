from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
from pydantic import model_validator, field_validator


############################## Material Schemas ##############################

class MaterialBase(BaseModel):
    """Base material schema"""
    material_code: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    uom: Optional[str] = None  # MT, KG, BAG
    is_batch_weighing_allowed: Optional[bool] = None
    is_active: Optional[bool] = None
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class MaterialIn(MaterialBase):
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
                "material_code": "MAT001",
                "name": "Cement",
                "description": "Portland Cement Type I",
                "uom": "MT",
                "is_batch_weighing_allowed": True,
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
        """Convert to MaterialBase with auto-set timestamps for new material creation"""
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


class MaterialOut(MaterialBase):
    """Schema for material output"""
    id: int
    created_at: datetime | str
    updated_at: datetime | str
    tenant_id: int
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


class MaterialListData(BaseModel):
    """Data structure for material list"""
    materials: list[MaterialOut]
    total: int
    skip: int
    limit: int
    msg: str | None = None
