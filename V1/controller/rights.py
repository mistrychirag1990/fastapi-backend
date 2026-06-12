from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError
from sqlalchemy import select,func,or_
from V1.modules.models.tenants_and_user import RoleModulePermissions,Module as Modules, Permission as Permissions, Role as Roles
from V1.modules.schemas.tenants_and_users import RoleModulePermissionsOut,RoleModulePermissionsIn,PermissionAllow,RoleModulePermissionsBase,RolePermissionsResponse
import io
import traceback
import re
from datetime import datetime, timezone
from typing import List
from V1.constant.message import (
    PERMISSIONS_FETCHED, PERMISSIONS_UPDATED, CLICKED_SAVE_PERMISSIONS, CLICKED_VIEW_PERMISSIONS
)



async def get_permissions_by_role_id(request,role_id, db):
    """Get permissions by role ID with N/A handling based on module's actve_permissions field"""
    try: 
        
        user = request.state.user
        
        tenant_id = int(user.get("tenant_id"))
        
        # Get role name for audit message
        role_result = await db.execute(select(Roles).where(Roles.id == role_id,Roles.tenant_id == tenant_id))
        role = role_result.scalar_one_or_none()
        role_name = role.name if role else None
        
        # Get all active modules with their actve_permissions
        modules_result = await db.execute(
            select(Modules).where(Modules.status == 1)
        )
        all_modules = modules_result.scalars().all()
        
        # Create a mapping of module_id to actve_permissions
        module_permissions_map = {
            module.id: module.actve_permissions if module.actve_permissions else []
            for module in all_modules
        }
        
        # Query all role-module-permissions for the given role_id
        result = await db.execute(
            select(RoleModulePermissions).where(RoleModulePermissions.role_id == role_id)
        )
        role_module_permissions = result.scalars().all()

        # Get all permissions
        permissions_result = await db.execute(select(Permissions))
        all_permissions = permissions_result.scalars().all()

        # If no permissions found, return N/A data for all modules
        if not role_module_permissions:
            # Build response with N/A for all permissions
            modules_list = []
            for module in all_modules:
                module_id = module.id
                active_permission_ids = module_permissions_map.get(module_id, [])
                
                permission_allow = []
                for perm in all_permissions:
                    permission_id = perm.id
                    
                    # Check if this permission is active for this module
                    if permission_id not in active_permission_ids:
                        allowed_value = "N/A"
                    else:
                        allowed_value = False  # Not granted
                    
                    permission_allow.append(
                        PermissionAllow(
                            allowed=allowed_value,
                            permission_id=permission_id,
                            created_at=None,
                            updated_at=None
                        )
                    )
                
                modules_list.append(
                    RoleModulePermissionsBase(
                        module_id=module_id,
                        permission_allow=permission_allow
                    )
                )
            
            return RolePermissionsResponse(modules=modules_list,msg=PERMISSIONS_FETCHED(role_name=role_name))

        # Create a mapping of (module_id, permission_id) -> RoleModulePermissions for quick lookup
        role_permissions_map = {
            (perm.module_id, perm.permission_id): perm
            for perm in role_module_permissions
        }
        
        # Build response with ALL permissions for ALL modules
        modules_list = []
        for module in all_modules:
            module_id = module.id
            active_permission_ids = module_permissions_map.get(module_id, [])
            
            permission_allow = []
            for perm in all_permissions:
                permission_id = perm.id
                
                # Check if this permission is active for this module
                if permission_id not in active_permission_ids:
                    # Permission is N/A for this module (not applicable)
                    allowed_value = "N/A"
                    created_at = None
                    updated_at = None
                else:
                    # Check if there's a role permission record for this module-permission combo
                    role_perm = role_permissions_map.get((module_id, permission_id))
                    if role_perm:
                        # Use the actual allowed value from database
                        allowed_value = role_perm.allowed
                        created_at = role_perm.created_at
                        updated_at = role_perm.updated_at
                    else:
                        # Permission is active but not granted yet
                        allowed_value = False
                        created_at = None
                        updated_at = None
                
                permission_allow.append(
                    PermissionAllow(
                        allowed=allowed_value,
                        permission_id=permission_id,
                        created_at=created_at,
                        updated_at=updated_at
                    )
                )
            
            modules_list.append(
                RoleModulePermissionsBase(
                    module_id=module_id,
                    permission_allow=permission_allow
                )
            )
        
        # Return grouped response
        return  RolePermissionsResponse(modules=modules_list,msg=PERMISSIONS_FETCHED(role_name=role_name))

    
    except Exception as e:
       
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError( 
                message="INTERNAL_SERVER_ERROR",
                details=f"Failed to fetch permissions: {str(e)}",
                status_code=500,
                msg=f"Failed to fetch permissions: {str(e)}",
                error_code="INTERNAL_SERVER_ERROR"
            )

               
async def create_update_role_module_permissions(request,role_id: int,role_module_permissions_data: List[RoleModulePermissionsIn], db):
    try:
        # Get role name for audit message
        role_result = await db.execute(select(Roles).where(Roles.id == role_id))
        role = role_result.scalar_one_or_none()
        role_name = role.name if role else None
        
        for module in role_module_permissions_data:
            model_id = module.module_id
            permission_allow = module.permission_allow
            for permission in permission_allow:
                allowed = permission.allowed
                permission_id = permission.permission_id
                # For each module and permission combination:
                existing_record = await db.execute(
                    select(RoleModulePermissions).where(
                        RoleModulePermissions.role_id == role_id,
                        RoleModulePermissions.module_id == model_id,
                        RoleModulePermissions.permission_id == permission_id
                    )
                )
                existing_role_module_permission = existing_record.scalar_one_or_none()
                if existing_role_module_permission:
                    # Update existing record
                    if existing_role_module_permission.allowed != allowed:
                       
                        existing_role_module_permission.allowed = allowed
                        existing_role_module_permission.updated_at = datetime.now(timezone.utc)
                        await db.commit()
                       
                else:
                    # Create new record
                    new_role_module_permission = RoleModulePermissions(role_id=role_id,module_id=model_id,permission_id=permission_id,allowed=allowed)
                    db.add(new_role_module_permission)
                    await db.commit()
                   
        data = await get_permissions_by_role_id(request,role_id, db)
        data.msg = PERMISSIONS_UPDATED(role_name=role_name)
        return data
    except Exception as e:
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
            message="INTERNAL_SERVER_ERROR",
            details=f"Failed to update role module permissions: {str(e)}",
            status_code=500,
            msg=f"Failed to update role module permissions: {str(e)}",
            error_code="INTERNAL_SERVER_ERROR"
        )
        

