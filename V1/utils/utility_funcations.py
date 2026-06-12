
from sqlalchemy import text
from sqlalchemy import select
from V1.modules.models.tenants_and_user import User, Role, RoleModulePermissions, Module, Permission
import re

async def get_user_modules(user_id: int, db):
    """
    Get all modules and permissions for a user based on their role.
    Returns modules with their allowed permissions.
    """
    # Build ORM query - User has role_id directly, no UserRoles table
    query = (
        select(
            User.id.label("user_id"),
            User.username.label("user_name"),
            User.role_id,
            RoleModulePermissions.module_id,
            Module.code.label("module_name"),
            Module.status.label("m_status"),
            Permission.id.label("per_id"),
            Permission.code.label("p_name"),
            RoleModulePermissions.allowed,
        )
        .join(RoleModulePermissions, RoleModulePermissions.role_id == User.role_id)
        .join(Module, Module.id == RoleModulePermissions.module_id)
        .join(Permission, Permission.id == RoleModulePermissions.permission_id)
        .where(User.id == user_id, Module.status == 1)
    )

    # result = await db.execute(query, {"user_id": user_id})
    result = await db.execute(query)
    rows = result.mappings().all()   # returns list of dict-like rows

    # Reshape into desired format
    modules_dict = {}
    for row in rows:
        module_id = row["module_id"]
        if module_id not in modules_dict:
            modules_dict[module_id] = {
                "module_id": module_id,
                "module_name": row["module_name"],   # <-- Added
                "permission_allow": []
            }
        modules_dict[module_id]["permission_allow"].append({
            "allowed": row["allowed"],
            "permission_id": row["per_id"],
            "permission_name": row["p_name"],   # <-- Added

        })

    # Convert dict -> list
    # modules = list(modules_dict.values())
    modules = [
        module
        for module in modules_dict.values()
        if any(p["allowed"] for p in module["permission_allow"])
    ]
    
    # 🔥 ADD DASHBOARD MODULE IF NOT PRESENT
    # ---------------------------------------------------------
    # dashboard_exists = any(m["module_id"] == DASHBOARD_MODULE_ID for m in modules)

    # if not dashboard_exists:
    #     modules.append({
    #         "module_id": DASHBOARD_MODULE_ID,
    #         "permission_allow": [
    #             {
    #                 "allowed": True,             # give full access or view access
    #                 "permission_id": RIGHTS_VIEW
    #             }
    #         ]
    #     })

    return modules




def parse_scale_data(data,device):
    """
    Parse scale data from various formats and extract weight value.
    Handles concatenated/continuous data streams by finding the most recent complete reading.

    Args:
        data: Raw data string from scale (may include control characters and multiple readings)

    Returns:
        tuple: (weight_value, format_type)
    """
   
   
   
    
    # Remove control characters from beginning and end
    cleaned_data = data.strip('\x02\x03\r\n\x00')

    # Determine divisor: prefer division_by, then precision, then 1.0
    try:
        divisor = (device.division_by if getattr(device, 'division_by', None) else None)
        if divisor in (None, 0):
            divisor = (device.precision if getattr(device, 'precision', None) else None)
        if divisor in (None, 0):
            divisor = 1.0
    except Exception:
        divisor = 1.0

    # Split by common delimiters to find individual readings
    # Look for patterns that indicate complete readings
    readings = []

    # Split by common patterns that indicate new readings
    # Pattern for #0 format: \x02#0 sequences
    if '\x02#0' in cleaned_data:
        parts = re.split(r'(\x02#0[^\x02\r\n]*)', cleaned_data)
        for part in parts:
            if part.startswith('\x02#0') and ('\r' in part or '\n' in part or part == parts[-1]):
                readings.append(part.strip('\x02\x03\r\n\x00'))

    # Pattern for ST,GS format
    stgs_parts = re.findall(r'(ST,GS[01][+-]\s+[0-9]+(?:\.[0-9]+)?)', cleaned_data)
    readings.extend(stgs_parts)

    # Pattern for ST,GST format
    stgst_parts = re.findall(r'(ST,GST1[+-]\s+[0-9]+\.[0-9]+)', cleaned_data)
    readings.extend(stgst_parts)

    # If no specific patterns found, use the whole cleaned data as fallback
    if not readings:
        readings = [cleaned_data]

    # Try to parse each reading, starting from the most recent
    for reading in reversed(readings):
        if not reading.strip():
            continue

        # Pattern 1: #0 followed by space and large number (like #0 000388000000)
        pattern1 = r'#0\s+([0-9]+)'
        match = re.search(pattern1, reading)
        if match:
            weight_str = match.group(1)
            weight = float(weight_str) / divisor
            # weight = float(weight_str)
            return weight, "format1"

        # Pattern 2: ST,GS format (like ST,GS1+ 38.7 or ST,GS0+ 38.7)
        pattern2 = r'ST,GS[01]([+-])\s+([0-9]+(?:\.[0-9]+)?)'
        match = re.search(pattern2, reading)
        if match:
            sign = 1 if match.group(1) == '+' else -1
            weight_str = match.group(2)
            return sign * float(weight_str), "format2"

        # Pattern 3: ST,GST1+ format (like ST,GST1+ 38.60)
        pattern3 = r'ST,GST1([+-])\s+([0-9]+\.[0-9]+)'
        match = re.search(pattern3, reading)
        if match:
            sign = 1 if match.group(1) == '+' else -1
            weight_str = match.group(2)
            return sign * float(weight_str), "format3"

        # Pattern 4: OS,GS format (like OS,GS,+00038.3KG)
        pattern4 = r'OS,GS,([+-])([0-9]+(?:\.[0-9]+)?)KG'
        match = re.search(pattern4, reading)
        if match:
            sign = 1 if match.group(1) == '+' else -1
            weight_str = match.group(2)
            return sign * float(weight_str), "format4"

        # Pattern 5: Number @ format (like 121@A 37534 or 121@@ 37534)
        # pattern5 = r'([0-9]+)@@?\s+([0-9]+)'
        # match = re.search(pattern5, reading)
        # if match:
        #     weight_str = match.group(3)
        #     print("weight_str",weight_str)
        #     return float(weight_str), "format5"
        # Pattern 5: Number @ format (like 121@A 37534 or 121@@ 37534)
        pattern5 = r'([0-9]+)@+[A-Za-z]?\s+([0-9]+)'
        match = re.search(pattern5, reading)
        if match:
            weight_str = match.group(2)  # ✅ weight is in second capture group
            print(f"Pattern 5 matched: weight_str={weight_str}")
            weight = float(weight_str) / divisor
            return weight, "format5"

        # # Pattern 5: Number @ format (like 121@A 37534, 121@@ 37534, or 121@Q 63347)
        # pattern5 = r'([0-9]+)@([A-Z])?\s*([0-9]+)?'
        # match = re.search(pattern5, reading)
        # if match:
        #     weight_str = match.group(3) if match.group(3) else match.group(1)
        #     print(f"Pattern5 matched: weight_str='{weight_str}', full_match='{match.group(0)}'")
        #     return float(weight_str), "format5"

        # Pattern 6: Number !! format (like 0!!   000    6400 where 6400 should be 6.4)
        pattern6 = r'\d+!!\s+\d+\s+(\d+)'
        match = re.search(pattern6, reading)
        if match:
            weight_str = match.group(1)  # Extract the weight value
            print(f"Pattern 6 matched: weight_str={weight_str}")
            weight = float(weight_str) / divisor
            return weight, "format6"

        # Pattern 7: Simple decimal number (fallback)
        pattern7 = r'([0-9]+\.[0-9]+)'
        match = re.search(pattern7, reading)
        if match:
            return float(match.group(1)), "format7_decimal"

        # Pattern 7: Simple integer (fallback)
        # pattern7 = r'([0-9]+)'
        # match = re.search(pattern7, reading)
        # if match:
        #     return float(match.group(1)), "format7_integer"

    # If no pattern matches, try using start_index and end_index from device config
    start_marker = device.start_index
    end_marker = device.end_index
    
    if start_marker is not None and end_marker is not None:
        print(f"Using start_marker='{start_marker}' and end_marker='{end_marker}' for parsing")
        try:
            # If they're strings, use them as search markers
            if isinstance(start_marker, str) and isinstance(end_marker, str):
                # Find the start marker
                start_pos = data.find(start_marker)
                if start_pos != -1:
                    # Move past the start marker
                    start_pos += len(start_marker)
                    
                    # Find the end marker after the start position
                    end_pos = data.find(end_marker, start_pos)
                    
                    if end_pos != -1:
                        # Extract the substring between markers
                        weight_str = data[start_pos:end_pos].strip()
                    else:
                        # If no end marker found, extract until we hit non-digit/non-decimal
                        weight_str = ""
                        for char in data[start_pos:]:
                            if char.isdigit() or char == '.':
                                weight_str += char
                            elif weight_str:  # Stop when we hit non-digit after collecting digits
                                break
                    
                    if weight_str:
                        weight = float(weight_str) / divisor
                        print(f"Extracted weight_str='{weight_str}' -> weight={weight}")
                        return weight, "substring_extraction"
            # If they're integers, use them as slice indices
            elif isinstance(start_marker, int) and isinstance(end_marker, int):
                weight_str = data[start_marker:end_marker].strip()
                weight = float(weight_str) / divisor
                return weight, "substring_extraction"
        except (ValueError, IndexError) as e:
            print(f"Error in substring extraction: {e}")
            pass
    
    # If no pattern matches, return 0 and indicate unknown format
    return 0.0, "unknown"