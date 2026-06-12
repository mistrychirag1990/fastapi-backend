from pydantic import BaseModel, Field, ConfigDict, model_validator,field_validator
from typing import Optional,List
from datetime import datetime,timezone
from enum import Enum

# Authentication Schemas
class LoginIn(BaseModel):
    """Schema for user login request"""
    username: str = Field(..., description="username")
    password: str = Field(...,  description="User password")


class RefreshTokenIn(BaseModel):
    """Schema for refresh token request"""
    refresh_token: str = Field(..., description="Refresh token")


class ChangePasswordIn(BaseModel):
    old_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=6, description="New password")


class ForgotPasswordIn(BaseModel):
    username: str = Field(..., description="Username")
    new_password: str = Field(..., min_length=6, description="New password")


class ResetPasswordIn(BaseModel):
    token: str = Field(..., description="Password reset token")
    new_password: str = Field(..., min_length=6, description="New password")

####################################### User Schemas #######################################

class UserBase(BaseModel):
    # tenant_id: int
    role_id: Optional[int] = None
    username: str = Field(..., min_length=1, max_length=100)
    full_name: Optional[str] = Field(None, max_length=255)
    email: Optional[str] = Field(None, max_length=255)
    mobile: Optional[str] = Field(None, max_length=30)
    is_active: Optional[bool] = True
    password: Optional[str] = Field(None, description="Password for the user")    


    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}

class UserIn(UserBase):
    """Schema for creating a new user"""

    @staticmethod
    def json_schema_extra(schema: dict, _):
        schema.pop("required", None)
        for prop in schema.get("properties", {}).values():
            prop.pop("title", None)
        schema["example"] = {
            "role_id": 1,
            "username": "username",
            "full_name": "full_name",
            "email": "email",
            "mobile": "mobile",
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



class UserOut(UserBase):
    """Schema for user output"""
    id: int
    tenant_id: int
    last_login_at: Optional[datetime|str] = None
    created_at: Optional[datetime|str] = None
    updated_at: Optional[datetime|str] = None
    role_name: Optional[str] = None
    role_code : Optional[str] = None
    msg: Optional[str] = None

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


class UserListData(BaseModel):
    """Schema for paginated user list"""
    users: list[UserOut]
    total: int
    skip: int
    limit: int
    msg: Optional[str] = None

class UsersSortField(str, Enum):
    UPDATED_AT = "updated_at"
    ID = "id"
    NAME = "full_name"
    USERNAME = "username"
    STATUS = "is_active"
    ROLE = "role_id"
    

####################################### Permission Schemas #######################################

class PermissionBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=100, description="Unique permission code")
    description: Optional[str] = None


class PermissionIn(PermissionBase):
    """Schema for creating a new permission"""
    pass


class PermissionOut(PermissionBase):
    """Schema for permission output"""
    id: int

    model_config = ConfigDict(from_attributes=True)
    
####################################### Roles Schemas #######################################

class RolesBase(BaseModel):
    """
    Base schema for Roles with common attributes
    """
    code: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    is_system: Optional[bool] = False

    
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
                "code": "Roles Code",
                "name": "Roles Name",
                "description": "Roles Description",
                "is_system": False
            }


class RolesIn(RolesBase):
    """
    Schema for creating / updating a Roles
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
                "code": "Roles Code",
                "name": "Roles Name",
                "description": "Roles Description",
                "is_system": False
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
        """Convert to RolesBase with auto-set timestamps for new Roles creation"""
        current_time = datetime.now(timezone.utc)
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

class RolesOut(RolesBase):
    """
    Schema for Roles response
    """
    id: int
    tenant_id: int
    created_at: datetime | str
    updated_at: datetime | str
    msg: Optional[str] = None
   
    
    @field_validator('created_at')
    @classmethod
    def format_created_at(cls, v: datetime | str) -> str:
        if isinstance(v, datetime):
            return v.strftime('%m/%d/%Y %I:%M %p')
        # return v.strftime('%m/%d/%Y %I:%M %p')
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

class RolesSortField(str, Enum):
    UPDATED_AT = "updated_at"
    ID = "id"
    NAME = "name"
    STATUS = "status"
    
class RolesStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
     
class RolesListOut(BaseModel):
    roles: List[RolesOut]
    total: int
    skip: int
    limit: int
    sort_by: RolesSortField
    ascending: bool
    msg: Optional[str] = None
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True} 

# -------------------------- Modules --------------------------------


class ModulesBase(BaseModel):
    """
    Base schema for Modules with common attributes
    """
    code: Optional[str] = None
    status: Optional[int] = 0
    description: Optional[str] = None
    actve_permissions: Optional[list] = None
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}
        
    @staticmethod
    def json_schema_extra(schema: dict, _):
        schema.pop("required", None)
        for prop in schema.get("properties", {}).values():
            prop.pop("title", None)
        schema["example"] = {
            "code": "Dashboard",
            "status": 1,
            "description": "Modules Description",
            "actve_permissions": [1, 2, 3, 4]
        }
        
        

class ModulesIn(ModulesBase):
    """
    Schema for creating / updating a Modules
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
                "code": "Dashboard",
                "status": 1,
                "description": "Modules Description",
                "actve_permissions": [1, 2, 3, 4]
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
        """Convert to RolesBase with auto-set timestamps for new Roles creation"""
        current_time = datetime.now(timezone.utc)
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

class ModulesOut(ModulesBase):
    """
    Schema for Modules response
    """
    id: int
    created_at: datetime | str
    updated_at: datetime | str
    
    @field_validator('created_at')
    @classmethod
    def format_created_at(cls, v: datetime | str) -> str:
        if isinstance(v, datetime):
            return v.strftime('%m/%d/%Y %I:%M %p')
        # return v.strftime('%m/%d/%Y %I:%M %p')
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

class ModulesSortField(str, Enum):
    UPDATED_AT = "updated_at"
    ID = "id"
    CODE = "code"
    STATUS = "status"
    
     
class ModulesListOut(BaseModel):
    modules: List[ModulesOut]
    total: int
    # skip: int
    # limit: int
    sort_by: ModulesSortField
    ascending: bool
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True} 
        
#------------------------------------------------------------------------------
#-------------------------- Permissions --------------------------------------  

class PermissionsBase(BaseModel):
    """
    Base schema for Permissions with common attributes
    """
    code: Optional[str] = None
    description: Optional[str] = None
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}
        
    @staticmethod
    def json_schema_extra(schema: dict, _):
        schema.pop("required", None)
        for prop in schema.get("properties", {}).values():
            prop.pop("title", None)
        schema["example"] = {
            "code": "Modules Code",
            "description": "Modules Description"
        }
        
        

class PermissionsIn(PermissionsBase):
    """
    Schema for creating / updating a Permissions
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
                "code": "Permissions Code",
                "description": "Permissions Description"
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
        """Convert to RolesBase with auto-set timestamps for new Roles creation"""
        current_time = datetime.now(timezone.utc)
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

class PermissionsOut(PermissionsBase):
    """
    Schema for Permissions response
    """
    id: int
    created_at: datetime | str
    updated_at: datetime | str
    
    @field_validator('created_at')
    @classmethod
    def format_created_at(cls, v: datetime | str) -> str:
        if isinstance(v, datetime):
            return v.strftime('%m/%d/%Y %I:%M %p')
        # return v.strftime('%m/%d/%Y %I:%M %p')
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

class PermissionsSortField(str, Enum):
    UPDATED_AT = "updated_at"
    ID = "id"
    NAME = "name"
    
     
class PermissionsListOut(BaseModel):
    permissions: List[PermissionsOut]
    total: int
    # skip: int
    # limit: int
    sort_by: PermissionsSortField
    ascending: bool
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True} 
    
#----------------------------------------------------------------------------
####################################### Role Permission Schemas #######################################

#-------------------------- Role Module Permissions --------------------------

class PermissionAllow(BaseModel):
    """
    Base schema for Permissions with common attributes
    """
    allowed: bool | str
    permission_id: int
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}
    
        
class RoleModulePermissionsBase(BaseModel):
    """
    Base schema for Permissions with common attributes
    """

    module_id: int
    permission_allow: Optional[List[PermissionAllow]] = None
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)
    
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}
        
    @staticmethod
    def json_schema_extra(schema: dict, _):
        schema.pop("required", None)
        for prop in schema.get("properties", {}).values():
            prop.pop("title", None)
        schema["example"] = {
            "module_id": 1,
            "permission_allow": [
                {
                    "permission_id": 1,
                    "allow": False
                }
            ]   
        }
        
        

class RoleModulePermissionsIn(RoleModulePermissionsBase):
    """
    Schema for creating / updating a Permissions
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
                "module_id": 1,
                "permission_allow": [
                    {
                        "permission_id": 1,
                        "allow": False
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
        """Convert to RolesBase with auto-set timestamps for new Roles creation"""
        current_time = datetime.now(timezone.utc)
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

class RoleModulePermissionsOut(RoleModulePermissionsBase):
    """
    Schema for Permissions response
    """
    # id: int
    created_at: datetime | str
    updated_at: datetime | str

    
    @field_validator('created_at')
    @classmethod
    def format_created_at(cls, v: datetime | str) -> str:
        if isinstance(v, datetime):
            return v.strftime('%m/%d/%Y %I:%M %p')
        # return v.strftime('%m/%d/%Y %I:%M %p')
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

class RoleModulePermissionsSortField(str, Enum):
    UPDATED_AT = "updated_at"
    ID = "id"
    ROLE_ID = "role_id"
    MODULE_ID = "module_id"
    PERMISSION_ID = "permission_id"
    
# Custom schema for the grouped role permissions response
class RolePermissionsResponse(BaseModel):
    """
    Schema for role permissions grouped by module response
    """
    modules: List[RoleModulePermissionsBase]
    msg: str = None

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}    

#------------------------------------------------------------------


####################################### Tenant Schemas #######################################

class TenantSubscriptionBase(BaseModel):
    plan_name: Optional[str] = Field(None, max_length=100)
    max_users: Optional[int] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_auto_renew: Optional[bool] = False
    billing_cycle: Optional[str] = Field(None, max_length=20, description="yearly, monthly")
    license_key_hash: Optional[str] = Field(None, max_length=255)
    status: Optional[str] = Field("pending_payment", max_length=30, description="active, expired, pending_payment")
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}



class TenantBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=50, description="Unique tenant code")
    legal_name: Optional[str] = Field(None, max_length=255, description="Legal name of the tenant")
    trade_name: Optional[str] = Field(None, max_length=255, description="Trade name of the tenant")
    address_line1: Optional[str] = Field(None, max_length=255)
    address_line2: Optional[str] = Field(None, max_length=255)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    pincode: Optional[str] = Field(None, max_length=20)
    timezone: Optional[str] = Field("UTC", max_length=100)
    default_language: Optional[str] = Field("en", max_length=10)
    status: Optional[str] = Field("trial", max_length=30, description="active, suspended, trial, closed")
    subscription: Optional[TenantSubscriptionBase] = None
    
    created_at: Optional[datetime] = Field(default=None, exclude=True)
    updated_at: Optional[datetime] = Field(default=None, exclude=True)

    class Config:
        from_attributes = True
        arbitrary_types_allowed = True
        populate_by_name = True
        json_schema_extra = {"by_alias": True}


class TenantIn(TenantBase):
    """Schema for creating a new tenant"""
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
               "code": "T1",
               "legal_name": "Legal Name",
               "trade_name": "Trade Name",
               "address_line1": "Address Line 1",
               "address_line2": "Address Line 2",
               "city": "City",
               "state": "State",
               "country": "Country",
               "pincode": "Pincode",
               "timezone": "UTC",
               "default_language": "en",
               "status": "trial",
               "subscription": {
                   "plan_name": "Plan Name",
                   "max_users": 10,
                   "start_date": "2022-01-01",
                   "end_date": "2022-12-31",
                   "is_auto_renew": True,
                   "billing_cycle": "monthly",
                   "license_key_hash": "License Key Hash",
                   "status": "active"
               }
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



class TenantOut(TenantBase):
    """Schema for tenant output"""
    id: int
    created_at: Optional[datetime|str] = None
    updated_at: Optional[datetime|str] = None
    msg: Optional[str] = None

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


class TenantListData(BaseModel):
    """Schema for paginated tenant list"""
    tenants: list[TenantOut]
    total: int
    skip: int
    limit: int
    msg: Optional[str] = None





