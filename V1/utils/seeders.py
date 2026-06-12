from sqlalchemy import select,func
from V1.utils.db import AsyncSessionLocal
from V1.modules.models.tenants_and_user import Permission, Module, Role,RoleModulePermissions,Tenant,User
from V1.utils.verifications import get_password_hash
from datetime import datetime, timezone
import sys
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

# Add project root to path (for standalone usage)
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from V1.utils.db import AsyncSessionLocal
from V1.utils.db import settings

async def seeder_intial_data(db: AsyncSession):
    """
    Create a default Permission if it doesn't exist.

    """
    try:
        
        # ==================== SEED Permission ====================
        Permission_data = [
            {"code": "Add", "description": "Create new records in this module"},
            {"code": "Edit", "description": "Modify existing records in this module"},
            {"code": "View", "description": "View records in this module"},
            {"code": "Delete", "description": "Delete records from this module"},
            
        ]
        
        for permission_data in Permission_data:
            result = await db.execute(select(Permission).where(Permission.code == permission_data["code"]))
            existing_permission = result.scalar_one_or_none()
            
            if not existing_permission:
                db.add(Permission(**permission_data))
                print(f"✓ Seeded permission: {permission_data['code']}")
            else:
                print(f"- Permission already exists: {permission_data['code']}")
        
        # Commit to ensure Role, Module, and Permission are available for FK references
        await db.commit()

        #################     Fetch first tenant (or create logic if required) #################
        result = await db.execute(select(Tenant).limit(1))
        tenant = result.scalar_one_or_none()

        if not tenant:
            print("⚠ No tenant found. Skipping role seeding and Admin user creation.")
            return

        # ==================== SEED Role ====================
        Role_data = [
            {"code": "Admin", "name": "Admin", "description": "System Administrator", "is_system": True},
            {"code": "SuperAdmin", "name": "Super Admin", "description": "System Super Administrator", "is_system": True},
        ]

        for role_data in Role_data:
            result = await db.execute(
                select(Role).where(
                    Role.tenant_id == tenant.id,
                    func.lower(func.trim(Role.code)) == role_data["code"].strip().lower(),
                )
            )
            existing_role = result.scalar_one_or_none()

            if not existing_role:
                db.add(Role(tenant_id=tenant.id, **role_data))
                print(f"✓ Seeded role: {role_data['code']}")
            else:
                print(f"- Role already exists: {role_data['code']}")

        await db.commit()
        
        
        # ==================== SEED Module ====================
        Module_data = [
            {"code": "Dashboard", "status": 1, "description": "Main dashboard and analytics", "actve_permissions": [3]},
            {"code": "Users", "status": 1, "description": "User management and profiles", "actve_permissions": [1, 2, 3, 4]},
            {"code": "Role", "status": 1, "description": "Role management and assignment", "actve_permissions": [1, 2, 3, 4]},
            # {"code": "Transporter", "status": 1, "description": "Transporter management and workflow", "actve_permissions": [1, 2, 3, 4]},
            # {"code": "Supplier", "status": 1, "description": "Supplier management and inventory", "actve_permissions": [1, 2, 3, 4]},
            {"code": "Vehicle", "status": 1, "description": "Vehicle management and monitoring", "actve_permissions": [1, 2, 3, 4]},
            {"code": "Driver", "status": 1, "description": "Driver management and monitoring", "actve_permissions": [1, 2, 3, 4]},
            {"code": "Material", "status": 1, "description": "Material management and tracking", "actve_permissions": [1, 2, 3, 4]},
            {"code": "Weighing", "status": 1, "description": "Weighing management and tracking", "actve_permissions": [1, 2, 3, 4]},
            {"code": "Rights", "status": 1, "description": "System configuration and settings", "actve_permissions": [1, 2, 3, 4]},
            {"code": "Audit Logs", "status": 1, "description": "Audit Logs view", "actve_permissions": [3]}, 
            {"code": "Customers", "status": 1, "description": "Customer management", "actve_permissions": [1, 2, 3, 4]},
            {"code": "Devices", "status": 1, "description": "Device management", "actve_permissions": [1, 2, 3, 4]},
            {"code": "Cameras", "status": 1, "description": "Camera management", "actve_permissions": [1, 2, 3]},
        ]
        
        for module_data in Module_data:
            result = await db.execute(select(Module).where(Module.code == module_data["code"]))
            existing_module = result.scalar_one_or_none()
            
            if not existing_module:
                db.add(Module(**module_data))
                print(f"✓ Seeded module: {module_data['code']}")
            else:
                print(f"- Module already exists: {module_data['code']}")
    
        await db.commit()
        
        # ==================== SEED ROLE MODULE Permission ====================
        # Give Admin role all active permissions for all modules based on actve_permissions field
        print("\n" + "=" * 60)
        print("Seeding Role Module Permission for Admin...")
        print("=" * 60)
        
        # Get the Admin role
        result = await db.execute(
            select(Role).where(
                Role.tenant_id == tenant.id,
                func.lower(func.trim(Role.code)) == "admin",
            )
        )
        admin_role = result.scalar_one_or_none()
        
        if admin_role:
            # Get all Module
            result = await db.execute(select(Module))
            all_Module = result.scalars().all()
            
            # Get all Permission
            result = await db.execute(select(Permission))
            all_Permission = result.scalars().all()
            
            # Create Permission for Admin role: only active permissions for each module
            for module in all_Module:
                # Get active permissions for this module
                active_permission_ids = module.actve_permissions if module.actve_permissions else []
                
                for permission in all_Permission:
                    # Skip if this permission is not active for this module
                    if permission.id not in active_permission_ids:
                        print(f"⊘ Skipped {permission.code} on {module.code} (not in actve_permissions)")
                        continue
                    
                    # Check if this permission already exists
                    result = await db.execute(
                        select(RoleModulePermissions).where(
                            RoleModulePermissions.role_id == admin_role.id,
                            RoleModulePermissions.module_id == module.id,
                            RoleModulePermissions.permission_id == permission.id
                        )
                    )
                    existing = result.scalar_one_or_none()
                    
                    if not existing:
                        role_permission = RoleModulePermissions(
                            role_id=admin_role.id,
                            module_id=module.id,
                            permission_id=permission.id,
                            allowed=True
                        )
                        db.add(role_permission)
                        await db.flush()  # Flush immediately to avoid batching issues
                        print(f"✓ Granted {permission.code} permission on {module.code} to Admin")
                    else:
                        print(f"- Permission already exists: {permission.code} on {module.code} for Admin")
            await db.commit()
        else:
            print("⚠ Admin role not found, skipping role Permission seeding")
            
            
        admin_username = "admin"

        # Check if admin user already exists
        result = await db.execute(
            select(User).where(User.username == admin_username)
        )
        existing_user = result.scalar_one_or_none()

        if existing_user:
            print("- Admin user already exists")
        else:
            hashed_password = get_password_hash(
                settings.USER_DEFAULT_PASSWORD
            )

            admin_user = User(
                tenant_id=tenant.id,
                role_id=admin_role.id,
                username=admin_username,
                full_name="System Administrator",
                email="admin@system.com",
                mobile=None,
                password=hashed_password,
                is_active=True,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )

            db.add(admin_user)
            await db.commit()
            await db.refresh(admin_user)

            print("✓ Admin user created successfully")
        
        
    except Exception as e:
        print(f"✗ Error creating admin user: {str(e)}")
        await db.rollback()
        raise


async def seed_all():
    """
    Run all seeders.
    """
    print("\n" + "="*60)
    print("  Running Database Seeders")
    print("="*60 + "\n")
    
    await seeder_intial_data()
    
    print("\n" + "="*60)
    print("  Seeding Complete!")
    print("="*60 + "\n")


if __name__ == "__main__":
    # Run seeders when this file is executed directly
    asyncio.run(seed_all())