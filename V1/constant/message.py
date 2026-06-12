# ============================================================================
# AUTHENTICATION MESSAGES
# ============================================================================

def AUTH_LOGIN_SUCCESS(username: str = None) -> str:
    """User login successful message"""
    if username:
        return f"User '{username}' entered credentials and logged in successfully"
    return "User entered credentials and logged in successfully"

def AUTH_LOGOUT_SUCCESS(username: str = None) -> str:
    """User logout successful message"""
    if username:
        return f"User '{username}' clicked logout and logged out successfully"
    return "User clicked logout and logged out successfully"

AUTH_TOKEN_INVALID = "Attempted to access system but token is invalid or expired"
AUTH_TOKEN_REFRESH_SUCCESS = "Token refreshed successfully"

def AUTH_PASSWORD_CHANGED(username: str = None) -> str:
    """Password changed successfully message"""
    if username:
        return f"User '{username}' clicked 'Change Password' and changed password successfully"
    return "User clicked 'Change Password' and changed password successfully"

def AUTH_PASSWORD_RESET_INITIATED(username: str = None) -> str:
    """Password reset initiated message"""
    if username:
        return f"User '{username}' clicked 'Forgot Password' and reset passsword successfully"
    return "User clicked 'Forgot Password' and reset passsword successfully"

AUTH_PASSWORD_RESET_SUCCESS = "User reset password successfully using reset link"
AUTH_UNAUTHORIZED = "Attempted to access system but unauthorized"
AUTH_FORBIDDEN = "Attempted to access resource but permission denied"

def AUTH_INVALID_CREDENTIALS(username: str = None) -> str:
    """Invalid credentials message"""
    if username:
        return f"User '{username}' attempted to login but entered invalid username or password"
    return "User attempted to login but entered invalid username or password"

AUTH_ACCOUNT_LOCKED = "User attempted to login but account has been locked. Please contact administrator"
AUTH_ACCOUNT_INACTIVE = "User attempted to login but account is inactive. Please contact administrator"

# ============================================================================
# ============================================================================
# ROLE MESSAGES
# ============================================================================

CLICKED_ADD_ROLE = "Clicked 'Add Role' button"
CLICKED_EDIT_ROLE = "Clicked 'Edit' button"
CLICKED_DELETE_ROLE = "Clicked 'Delete' button"

def ROLE_CREATED(role_name: str = None) -> str:
    """Role created successfully message"""
    if role_name:
        return f"{CLICKED_ADD_ROLE} and created new role '{role_name}' successfully"
    return f"{CLICKED_ADD_ROLE} and created new role successfully"

def ROLE_UPDATED(role_name: str = None) -> str:
    """Role updated successfully message"""
    if role_name:
        return f"{CLICKED_EDIT_ROLE} and updated role '{role_name}' details successfully"
    return f"{CLICKED_EDIT_ROLE} and updated role details successfully"

def ROLE_DELETED(role_name: str = None) -> str:
    """Role deleted successfully message"""
    if role_name:
        return f"{CLICKED_DELETE_ROLE} and removed role '{role_name}' from the system"
    return f"{CLICKED_DELETE_ROLE} and removed role from the system"

def ROLE_FETCHED(role_name: str = None) -> str:
    """Role details fetched successfully message"""
    if role_name:
        return f"Clicked on role '{role_name}' and viewed role details"
    return "Clicked on role and viewed role details"

ROLE_LIST_FETCHED = "Opened Roles page and viewed the list of all roles"

def ROLE_NOT_FOUND(role_name: str = None) -> str:
    """Role not found message"""
    if role_name:
        return f"Searched for role '{role_name}' but role was not found in the system"
    return "Searched for role but role was not found in the system"

def ROLE_ALREADY_EXISTS(role_name: str = None) -> str:
    """Role already exists message"""
    if role_name:
        return f"Attempted to create role '{role_name}' but role already exists in the system"
    return "Attempted to create role but role name already exists in the system"

ROLE_ASSIGNED = "Assigned role to user successfully"

# ============================================================================
# CUSTOMER MESSAGES
# ============================================================================

CLICKED_ADD_CUSTOMER = "Clicked 'Add Customer' button"
CLICKED_EDIT_CUSTOMER = "Clicked 'Edit' button"
CLICKED_DELETE_CUSTOMER = "Clicked 'Delete' button"

def CUSTOMER_CREATED(customer_name: str = None) -> str:
    """Customer created successfully message"""
    if customer_name:
        return f"{CLICKED_ADD_CUSTOMER} and created new customer '{customer_name}' successfully"
    return f"{CLICKED_ADD_CUSTOMER} and created new customer successfully"

def CUSTOMER_UPDATED(customer_name: str = None) -> str:
    """Customer updated successfully message"""
    if customer_name:
        return f"{CLICKED_EDIT_CUSTOMER} and updated customer '{customer_name}' details successfully"
    return f"{CLICKED_EDIT_CUSTOMER} and updated customer details successfully"

def CUSTOMER_DELETED(customer_name: str = None) -> str:
    """Customer deleted successfully message"""
    if customer_name:
        return f"{CLICKED_DELETE_CUSTOMER} and removed customer '{customer_name}' from the system"
    return f"{CLICKED_DELETE_CUSTOMER} and removed customer from the system"

def CUSTOMER_FETCHED(customer_name: str = None) -> str:
    """Customer details fetched successfully message"""
    if customer_name:
        return f"Clicked on customer '{customer_name}' and viewed customer details"
    return "Clicked on customer and viewed customer details"

CUSTOMER_LIST_FETCHED = "Opened Customers page and viewed the list of all customers"

def CUSTOMER_NOT_FOUND(customer_name: str = None) -> str:
    """Customer not found message"""
    if customer_name:
        return f"Searched for customer '{customer_name}' but customer was not found in the system"
    return "Searched for customer but customer was not found in the system"

def CUSTOMER_ALREADY_EXISTS(customer_name: str = None) -> str:
    """Customer already exists message"""
    if customer_name:
        return f"Attempted to create customer '{customer_name}' but customer already exists in the system"
    return "Attempted to create customer but customer already exists in the system"

# ============================================================================
# DEVICE MESSAGES
# ============================================================================

CLICKED_ADD_DEVICE = "Clicked 'Add Device' button"
CLICKED_EDIT_DEVICE = "Clicked 'Edit' button"
CLICKED_DELETE_DEVICE = "Clicked 'Delete' button"

def DEVICE_CREATED(device_name: str = None) -> str:
    """Device created successfully message"""
    if device_name:
        return f"{CLICKED_ADD_DEVICE} and created new device '{device_name}' successfully"
    return f"{CLICKED_ADD_DEVICE} and created new device successfully"

def DEVICE_UPDATED(device_name: str = None) -> str:
    """Device updated successfully message"""
    if device_name:
        return f"{CLICKED_EDIT_DEVICE} and updated device '{device_name}' details successfully"
    return f"{CLICKED_EDIT_DEVICE} and updated device details successfully"

def DEVICE_DELETED(device_name: str = None) -> str:
    """Device deleted successfully message"""
    if device_name:
        return f"{CLICKED_DELETE_DEVICE} and removed device '{device_name}' from the system"
    return f"{CLICKED_DELETE_DEVICE} and removed device from the system"

def DEVICE_FETCHED(device_name: str = None) -> str:
    """Device details fetched successfully message"""
    if device_name:
        return f"Clicked on device '{device_name}' and viewed device details"
    return "Clicked on device and viewed device details"

DEVICE_LIST_FETCHED = "Opened Devices page and viewed the list of all devices"

def DEVICE_NOT_FOUND(device_name: str = None) -> str:
    """Device not found message"""
    if device_name:
        return f"Searched for device '{device_name}' but device was not found in the system"
    return "Searched for device but device was not found in the system"

def DEVICE_ALREADY_EXISTS(device_name: str = None) -> str:
    """Device already exists message"""
    if device_name:
        return f"Attempted to create device '{device_name}' but device already exists in the system"
    return "Attempted to create device but device already exists in the system"

# ============================================================================
# CCTV SETTINGS MESSAGES
# ============================================================================

CLICKED_ADD_CCTV_SETTINGS = "Clicked 'Add CCTV Settings' button"
CLICKED_EDIT_CCTV_SETTINGS = "Clicked 'Edit' button"
CLICKED_DELETE_CCTV_SETTINGS = "Clicked 'Delete' button"

def CCTV_SETTINGS_CREATED(camera_name: str = None) -> str:
    """CCTV Settings created successfully message"""
    if camera_name:
        return f"{CLICKED_ADD_CCTV_SETTINGS} and created new CCTV settings for camera '{camera_name}' successfully"
    return f"{CLICKED_ADD_CCTV_SETTINGS} and created new CCTV settings successfully"

def CCTV_SETTINGS_UPDATED(camera_name: str = None) -> str:
    """CCTV Settings updated successfully message"""
    if camera_name:
        return f"{CLICKED_EDIT_CCTV_SETTINGS} and updated CCTV settings for camera '{camera_name}' successfully"
    return f"{CLICKED_EDIT_CCTV_SETTINGS} and updated CCTV settings successfully"

def CCTV_SETTINGS_DELETED(camera_name: str = None) -> str:
    """CCTV Settings deleted successfully message"""
    if camera_name:
        return f"{CLICKED_DELETE_CCTV_SETTINGS} and removed CCTV settings for camera '{camera_name}' from the system"
    return f"{CLICKED_DELETE_CCTV_SETTINGS} and removed CCTV settings from the system"

def CCTV_SETTINGS_FETCHED(camera_name: str = None) -> str:
    """CCTV Settings details fetched successfully message"""
    if camera_name:
        return f"Clicked on CCTV settings for camera '{camera_name}' and viewed settings details"
    return "Clicked on CCTV settings and viewed settings details"

CCTV_SETTINGS_LIST_FETCHED = "Opened CCTV Settings page and viewed the list of all CCTV settings"

def CCTV_SETTINGS_NOT_FOUND(camera_name: str = None) -> str:
    """CCTV Settings not found message"""
    if camera_name:
        return f"Searched for CCTV settings for camera '{camera_name}' but settings were not found in the system"
    return "Searched for CCTV settings but settings were not found in the system"

def CCTV_SETTINGS_ALREADY_EXISTS(camera_name: str = None) -> str:
    """CCTV Settings already exists message"""
    if camera_name:
        return f"Attempted to create CCTV settings for camera '{camera_name}' but settings already exist in the system"
    return "Attempted to create CCTV settings but settings already exist in the system"

# ============================================================================
# DRIVER MESSAGES
# ============================================================================

CLICKED_ADD_DRIVER = "Clicked 'Add Driver' button"
CLICKED_EDIT_DRIVER = "Clicked 'Edit' button"
CLICKED_DELETE_DRIVER = "Clicked 'Delete' button"

def DRIVER_CREATED(driver_name: str = None) -> str:
    """Driver created successfully message"""
    if driver_name:
        return f"{CLICKED_ADD_DRIVER} and created new driver '{driver_name}' successfully"
    return f"{CLICKED_ADD_DRIVER} and created new driver successfully"

def DRIVER_UPDATED(driver_name: str = None) -> str:
    """Driver updated successfully message"""
    if driver_name:
        return f"{CLICKED_EDIT_DRIVER} and updated driver '{driver_name}' details successfully"
    return f"{CLICKED_EDIT_DRIVER} and updated driver details successfully"

def DRIVER_DELETED(driver_name: str = None) -> str:
    """Driver deleted successfully message"""
    if driver_name:
        return f"{CLICKED_DELETE_DRIVER} and removed driver '{driver_name}' from the system"
    return f"{CLICKED_DELETE_DRIVER} and removed driver from the system"

def DRIVER_FETCHED(driver_name: str = None) -> str:
    """Driver details fetched successfully message"""
    if driver_name:
        return f"Clicked on driver '{driver_name}' and viewed driver details"
    return "Clicked on driver and viewed driver details"

DRIVER_LIST_FETCHED = "Opened Drivers page and viewed the list of all drivers"

def DRIVER_NOT_FOUND(driver_name: str = None) -> str:
    """Driver not found message"""
    if driver_name:
        return f"Searched for driver '{driver_name}' but driver was not found in the system"
    return "Searched for driver but driver was not found in the system"

def DRIVER_ALREADY_EXISTS(driver_name: str = None) -> str:
    """Driver already exists message"""
    if driver_name:
        return f"Attempted to create driver '{driver_name}' but driver already exists in the system"
    return "Attempted to create driver but driver already exists in the system"

 # ============================================================================
 # MATERIAL MESSAGES
 # ============================================================================

CLICKED_ADD_MATERIAL = "Clicked 'Add Material' button"
CLICKED_EDIT_MATERIAL = "Clicked 'Edit' button"
CLICKED_DELETE_MATERIAL = "Clicked 'Delete' button"

def MATERIAL_CREATED(material_name: str = None) -> str:
    """Material created successfully message"""
    if material_name:
        return f"{CLICKED_ADD_MATERIAL} and created new material '{material_name}' successfully"
    return f"{CLICKED_ADD_MATERIAL} and created new material successfully"

def MATERIAL_UPDATED(material_name: str = None) -> str:
    """Material updated successfully message"""
    if material_name:
        return f"{CLICKED_EDIT_MATERIAL} and updated material '{material_name}' details successfully"
    return f"{CLICKED_EDIT_MATERIAL} and updated material details successfully"

def MATERIAL_DELETED(material_name: str = None) -> str:
    """Material deleted successfully message"""
    if material_name:
        return f"{CLICKED_DELETE_MATERIAL} and removed material '{material_name}' from the system"
    return f"{CLICKED_DELETE_MATERIAL} and removed material from the system"

def MATERIAL_FETCHED(material_name: str = None) -> str:
    """Material details fetched successfully message"""
    if material_name:
        return f"Clicked on material '{material_name}' and viewed material details"
    return "Clicked on material and viewed material details"

MATERIAL_LIST_FETCHED = "Opened Materials page and viewed the list of all materials"

def MATERIAL_NOT_FOUND(material_name: str = None) -> str:
    """Material not found message"""
    if material_name:
        return f"Searched for material '{material_name}' but material was not found in the system"
    return "Searched for material but material was not found in the system"

def MATERIAL_ALREADY_EXISTS(material_name: str = None) -> str:
    """Material already exists message"""
    if material_name:
        return f"Attempted to create material '{material_name}' but material already exists in the system"
    return "Attempted to create material but material already exists in the system"

 # ============================================================================
 # PROCESS DETAIL MESSAGES
 # ============================================================================

CLICKED_ADD_PROCESS_DETAIL = "Clicked 'Add Process Detail' button"
CLICKED_EDIT_PROCESS_DETAIL = "Clicked 'Edit Process Detail' button"
CLICKED_DELETE_PROCESS_DETAIL = "Clicked 'Delete Process Detail' button"

def PROCESS_DETAIL_CREATED(sr_no: str = None) -> str:
    """Process detail created successfully message"""
    if sr_no:
        return f"{CLICKED_ADD_PROCESS_DETAIL} and created process detail '{sr_no}' successfully"
    return f"{CLICKED_ADD_PROCESS_DETAIL} and created process detail successfully"

def PROCESS_DETAIL_UPDATED(sr_no: str = None) -> str:
    """Process detail updated successfully message"""
    if sr_no:
        return f"{CLICKED_EDIT_PROCESS_DETAIL} and updated process detail '{sr_no}' successfully"
    return f"{CLICKED_EDIT_PROCESS_DETAIL} and updated process detail successfully"

def PROCESS_DETAIL_DELETED(sr_no: str = None) -> str:
    """Process detail deleted successfully message"""
    if sr_no:
        return f"{CLICKED_DELETE_PROCESS_DETAIL} and deleted process detail '{sr_no}' successfully"
    return f"{CLICKED_DELETE_PROCESS_DETAIL} and deleted process detail successfully"

def PROCESS_DETAIL_FETCHED(sr_no: str = None) -> str:
    """Process detail fetched successfully message"""
    if sr_no:
        return f"Clicked on process detail '{sr_no}' and viewed process details"
    return "Clicked on process detail and viewed process details"

PROCESS_DETAIL_LIST_FETCHED = "Opened Process Details page and viewed the list of all process details"

def PROCESS_DETAIL_NOT_FOUND() -> str:
    """Process detail not found message"""
    return "Searched for process detail but process detail was not found in the system"


 # ============================================================================
 # TENANT MESSAGES
 # ============================================================================

CLICKED_ADD_TENANT = "Clicked 'Add Tenant' button"
CLICKED_EDIT_TENANT = "Clicked 'Edit Tenant' button"
CLICKED_DELETE_TENANT = "Clicked 'Delete Tenant' button"

def TENANT_CREATED(tenant_code: str = None) -> str:
    """Tenant created successfully message"""
    if tenant_code:
        return f"{CLICKED_ADD_TENANT} and created tenant '{tenant_code}' successfully"
    return f"{CLICKED_ADD_TENANT} and created tenant successfully"

def TENANT_UPDATED(tenant_code: str = None) -> str:
    """Tenant updated successfully message"""
    if tenant_code:
        return f"{CLICKED_EDIT_TENANT} and updated tenant '{tenant_code}' successfully"
    return f"{CLICKED_EDIT_TENANT} and updated tenant successfully"

def TENANT_DELETED(tenant_code: str = None) -> str:
    """Tenant deleted successfully message"""
    if tenant_code:
        return f"{CLICKED_DELETE_TENANT} and deleted tenant '{tenant_code}' successfully"
    return f"{CLICKED_DELETE_TENANT} and deleted tenant successfully"

def TENANT_FETCHED(tenant_code: str = None) -> str:
    """Tenant fetched successfully message"""
    if tenant_code:
        return f"Clicked on tenant '{tenant_code}' and viewed tenant details"
    return "Clicked on tenant and viewed tenant details"

TENANT_LIST_FETCHED = "Opened Tenants page and viewed the list of all tenants"

def TENANT_NOT_FOUND(tenant_code: str = None) -> str:
    """Tenant not found message"""
    if tenant_code:
        return f"Searched for tenant '{tenant_code}' but tenant was not found in the system"
    return "Searched for tenant but tenant was not found in the system"

def TENANT_ALREADY_EXISTS(tenant_code: str = None) -> str:
    """Tenant already exists message"""
    if tenant_code:
        return f"Attempted to create tenant '{tenant_code}' but tenant already exists in the system"
    return "Attempted to create tenant but tenant already exists in the system"


 # ============================================================================
 # USER MESSAGES
 # ============================================================================

CLICKED_ADD_USER = "Clicked 'Add User' button"
CLICKED_EDIT_USER = "Clicked 'Edit User' button"
CLICKED_DELETE_USER = "Clicked 'Delete User' button"

def USER_CREATED(username: str = None) -> str:
    """User created successfully message"""
    if username:
        return f"{CLICKED_ADD_USER} and created user '{username}' successfully"
    return f"{CLICKED_ADD_USER} and created user successfully"

def USER_UPDATED(username: str = None) -> str:
    """User updated successfully message"""
    if username:
        return f"{CLICKED_EDIT_USER} and updated user '{username}' successfully"
    return f"{CLICKED_EDIT_USER} and updated user successfully"

def USER_DELETED(username: str = None) -> str:
    """User deleted successfully message"""
    if username:
        return f"{CLICKED_DELETE_USER} and deleted user '{username}' successfully"
    return f"{CLICKED_DELETE_USER} and deleted user successfully"

def USER_FETCHED(username: str = None) -> str:
    """User fetched successfully message"""
    if username:
        return f"Clicked on user '{username}' and viewed user details"
    return "Clicked on user and viewed user details"

USER_LIST_FETCHED = "Opened Users page and viewed the list of all users"

def USER_NOT_FOUND(username: str = None) -> str:
    """User not found message"""
    if username:
        return f"Searched for user '{username}' but user was not found in the system"
    return "Searched for user but user was not found in the system"

def USER_ALREADY_EXISTS(username: str = None) -> str:
    """User already exists message"""
    if username:
        return f"Attempted to create user '{username}' but user already exists in the system"
    return "Attempted to create user but user already exists in the system"


 # ============================================================================
 # VEHICLE MESSAGES
 # ============================================================================

CLICKED_ADD_VEHICLE = "Clicked 'Add Vehicle' button"
CLICKED_EDIT_VEHICLE = "Clicked 'Edit Vehicle' button"
CLICKED_DELETE_VEHICLE = "Clicked 'Delete Vehicle' button"

def VEHICLE_CREATED(vehicle_no: str = None) -> str:
    """Vehicle created successfully message"""
    if vehicle_no:
        return f"{CLICKED_ADD_VEHICLE} and created vehicle '{vehicle_no}' successfully"
    return f"{CLICKED_ADD_VEHICLE} and created vehicle successfully"

def VEHICLE_UPDATED(vehicle_no: str = None) -> str:
    """Vehicle updated successfully message"""
    if vehicle_no:
        return f"{CLICKED_EDIT_VEHICLE} and updated vehicle '{vehicle_no}' successfully"
    return f"{CLICKED_EDIT_VEHICLE} and updated vehicle successfully"

def VEHICLE_DELETED(vehicle_no: str = None) -> str:
    """Vehicle deleted successfully message"""
    if vehicle_no:
        return f"{CLICKED_DELETE_VEHICLE} and deleted vehicle '{vehicle_no}' successfully"
    return f"{CLICKED_DELETE_VEHICLE} and deleted vehicle successfully"

def VEHICLE_FETCHED(vehicle_no: str = None) -> str:
    """Vehicle fetched successfully message"""
    if vehicle_no:
        return f"Clicked on vehicle '{vehicle_no}' and viewed vehicle details"
    return "Clicked on vehicle and viewed vehicle details"

VEHICLE_LIST_FETCHED = "Opened Vehicles page and viewed the list of all vehicles"

def VEHICLE_NOT_FOUND(vehicle_no: str = None) -> str:
    """Vehicle not found message"""
    if vehicle_no:
        return f"Searched for vehicle '{vehicle_no}' but vehicle was not found in the system"
    return "Searched for vehicle but vehicle was not found in the system"

def VEHICLE_ALREADY_EXISTS(vehicle_no: str = None) -> str:
    """Vehicle already exists message"""
    if vehicle_no:
        return f"Attempted to create vehicle '{vehicle_no}' but vehicle already exists in the system"
    return "Attempted to create vehicle but vehicle already exists in the system"

# ============================================================================
# RIGHTS/PERMISSIONS MESSAGES
# ============================================================================

CLICKED_SAVE_PERMISSIONS = "Clicked 'Save Permissions' button"
CLICKED_VIEW_PERMISSIONS = "Clicked 'View Permissions' button"

def PERMISSIONS_UPDATED(role_name: str = None) -> str:
    """Permissions updated successfully message"""
    if role_name:
        return f"{CLICKED_SAVE_PERMISSIONS} and updated permissions for role '{role_name}' successfully"
    return f"{CLICKED_SAVE_PERMISSIONS} and updated permissions successfully"

def PERMISSIONS_FETCHED(role_name: str = None) -> str:
    """Permissions fetched successfully message"""
    if role_name:
        return f"{CLICKED_VIEW_PERMISSIONS} and viewed permissions for role '{role_name}'"
    return f"{CLICKED_VIEW_PERMISSIONS} and viewed permissions"

def RIGHTS_LIST_FETCHED(role_name: str = None) -> str:
    """Rights list fetched successfully message"""
    if role_name:
        return f"Select role '{role_name}' and viewed the list of all rights for role '{role_name}'"
    return "Select role and viewed the list of all rights"


RIGHTS_CREATED = "Clicked 'Add Rights' and created rights successfully"
RIGHTS_UPDATED = "Clicked 'Edit Rights' and updated rights successfully"
RIGHTS_DELETED = "Clicked 'Delete Rights' and removed rights successfully"
RIGHTS_FETCHED = "Clicked on rights and viewed rights details"
RIGHTS_NOT_FOUND = "Searched for rights but rights were not found"
RIGHTS_ASSIGNED = "Assigned rights to user successfully"
# ============================================================================
# ============================================================================
# AUDIT LOG MESSAGES
# ============================================================================
CLICKED_AUDIT_LOG = "Clicked 'Audit Log' button"

def AUDIT_LOG_FETCHED() -> str:
    """Audit log fetched successfully message"""
    return "Clicked on audit log and viewed audit log details"
AUDIT_LOGS_LIST_FETCHED = f"{CLICKED_AUDIT_LOG} and viewed the list of all audit logs"
AUDIT_LOG_NOT_FOUND = "Audit log not found"
AUDIT_LOG_CREATED = "Audit log created successfully"

# ============================================================================
# REPORT MESSAGES
# ============================================================================

REPORT_GENERATED = "Report generated successfully"
REPORT_DOWNLOADED = "Audit Log Report downloaded successfully"
REPORT_FETCHED = "Report details fetched successfully"
REPORT_LIST_FETCHED = "Reports list fetched successfully"
REPORT_NOT_FOUND = "Report not found"
REPORT_EXPORT_SUCCESS = "Report exported successfully"

# ============================================================================
# DASHBOARD MESSAGES
# ============================================================================

DASHBOARD_DATA_FETCHED = "Dashboard data fetched successfully"
DASHBOARD_STATS_FETCHED = "Dashboard statistics fetched successfully"

# ============================================================================
# RIGHTS/PERMISSIONS MESSAGES
# ============================================================================

CLICKED_SAVE_PERMISSIONS = "Clicked 'Save Permissions' button"
CLICKED_VIEW_PERMISSIONS = "Clicked 'View Permissions' button"

def PERMISSIONS_UPDATED(role_name: str = None) -> str:
    """Permissions updated successfully message"""
    if role_name:
        return f"{CLICKED_SAVE_PERMISSIONS} and updated permissions for role '{role_name}' successfully"
    return f"{CLICKED_SAVE_PERMISSIONS} and updated permissions successfully"

def PERMISSIONS_FETCHED(role_name: str = None) -> str:
    """Permissions fetched successfully message"""
    if role_name:
        return f"{CLICKED_VIEW_PERMISSIONS} and viewed permissions for role '{role_name}'"
    return f"{CLICKED_VIEW_PERMISSIONS} and viewed permissions"

def RIGHTS_LIST_FETCHED(role_name: str = None) -> str:
    """Rights list fetched successfully message"""
    if role_name:
        return f"Select role '{role_name}' and viewed the list of all rights for role '{role_name}'"
    return "Select role and viewed the list of all rights"


RIGHTS_CREATED = "Clicked 'Add Rights' and created rights successfully"
RIGHTS_UPDATED = "Clicked 'Edit Rights' and updated rights successfully"
RIGHTS_DELETED = "Clicked 'Delete Rights' and removed rights successfully"
RIGHTS_FETCHED = "Clicked on rights and viewed rights details"
RIGHTS_NOT_FOUND = "Searched for rights but rights were not found"
RIGHTS_ASSIGNED = "Assigned rights to user successfully"

# ============================================================================
# FILE UPLOAD MESSAGES
# ============================================================================

FILE_UPLOADED = "File uploaded successfully"
FILE_UPLOAD_FAILED = "File upload failed"
FILE_INVALID_FORMAT = "Invalid file format"
FILE_TOO_LARGE = "File size exceeds maximum limit"
FILE_DELETED = "File deleted successfully"
FILE_DOWNLOADED = "File downloaded successfully"

# ============================================================================
# EMAIL MESSAGES
# ============================================================================

EMAIL_SENT = "Email sent successfully"
EMAIL_SEND_FAILED = "Failed to send email"
EMAIL_INVALID = "Invalid email address"

# ============================================================================
# VALIDATION MESSAGES
# ============================================================================

VALIDATION_ERROR = "Validation error occurred"
VALIDATION_SUCCESS = "Validation successful"
INVALID_INPUT = "Invalid input provided"
REQUIRED_FIELD_MISSING = "Required field is missing"
INVALID_DATE_FORMAT = "Invalid date format"
INVALID_TIME_FORMAT = "Invalid time format"
INVALID_DATETIME_FORMAT = "Invalid datetime format"

# ============================================================================
# GENERAL MESSAGES
# ============================================================================

OPERATION_SUCCESS = "Operation completed successfully"
OPERATION_FAILED = "Operation failed"
DATA_FETCHED = "Data fetched successfully"
DATA_SAVED = "Data saved successfully"
DATA_UPDATED = "Data updated successfully"
DATA_DELETED = "Data deleted successfully"
NO_DATA_FOUND = "No data found"
INVALID_REQUEST = "Invalid request"
SERVER_ERROR = "Internal server error occurred"
SERVICE_UNAVAILABLE = "Service temporarily unavailable"

# ============================================================================
# BATCH OPERATION MESSAGES
# ============================================================================

BATCH_OPERATION_SUCCESS = "Batch operation completed successfully"
BATCH_OPERATION_PARTIAL = "Batch operation partially completed"
BATCH_OPERATION_FAILED = "Batch operation failed"

# ============================================================================
# VERIFICATION MESSAGES
# ============================================================================

VERIFICATION_SUCCESS = "Verification completed successfully"
VERIFICATION_FAILED = "Verification failed"
VERIFICATION_PENDING = "Verification is pending"
VERIFICATION_DATA_INVALID = "Verification data is invalid"

# ============================================================================
# WEIGHT CAPTURE MESSAGES
# ============================================================================

WEIGHT_CAPTURED = "Clicked on capture weight and weight captured successfully"
WEIGHT_CAPTURE_FAILED = "Clicked on capture weight and failed to capture weight"
WEIGHT_DATA_INVALID = "Clicked on capture weight and invalid weight data"
WEIGHT_OUT_OF_RANGE = "Clicked on capture weight and weight is out of acceptable range"
WEIGHT_STABLE = "Clicked on capture weight and weight is stable"
WEIGHT_UNSTABLE = "Clicked on capture weight and weight is unstable"

# ============================================================================

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_success_message(entity: str, operation: str) -> str:
    """
    Generate a standardized success message for any entity and operation.
    
    Args:
        entity: The entity name (e.g., "User", "Product", "Process")
        operation: The operation performed (e.g., "created", "updated", "deleted", "fetched")
    
    Returns:
        Formatted success message
    
    Example:
        get_success_message("User", "created") -> "User created successfully"
    """
    return f"{entity} {operation} successfully"


def get_not_found_message(entity: str) -> str:
    """
    Generate a standardized not found message for any entity.
    
    Args:
        entity: The entity name (e.g., "User", "Product", "Process")
    
    Returns:
        Formatted not found message
    
    Example:
        get_not_found_message("User") -> "User not found"
    """
    return f"{entity} not found"


def get_already_exists_message(entity: str, field: str = "name") -> str:
    """
    Generate a standardized already exists message for any entity.
    
    Args:
        entity: The entity name (e.g., "User", "Product", "Process")
        field: The field that already exists (default: "name")
    
    Returns:
        Formatted already exists message
    
    Example:
        get_already_exists_message("User", "username") -> "User with this username already exists"
    """
    return f"{entity} with this {field} already exists"


def get_list_fetched_message(entity: str) -> str:
    """
    Generate a standardized list fetched message for any entity.
    
    Args:
        entity: The entity name in plural form (e.g., "Users", "Products", "Processes")
    
    Returns:
        Formatted list fetched message
    
    Example:
        get_list_fetched_message("Users") -> "Users list fetched successfully"
    """
    return f"{entity} list fetched successfully"
