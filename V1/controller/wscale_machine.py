import subprocess
import platform
import socket
import time
import asyncio
from typing import Dict, Any
from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from sqlalchemy import false, select
from V1.modules.models.device import Device
import traceback
import re
from V1.utils.utility_funcations import parse_scale_data
from V1.constant.message import (
    WEIGHT_CAPTURED, WEIGHT_CAPTURE_FAILED
)

async def ping_host(request,device_id,db):
    try:
        
       
        
        device = await db.execute(select(Device).where(Device.id == device_id))
        device = device.scalar_one_or_none()

        if not device:
            return {
                "msg": f"Machine not responding - device not found for device_id {device_id}",
                "device_id": device_id,
                "host": None,
                "active": False,
                "output": "Device not found",
                "error": f"No device found with device_id: {device_id}"
            }

        host = device.ip_address

        if not host:
            return {
                "msg": f"Machine not responding for balance id {device.balance_id} - no IP address configured",
                "device_id": device_id,
                "balance_id": device.balance_id,
                "host": None,
                "active": False,
                "output": "No IP address configured for device",
                "error": "Device has no IP address configured"
            }
        balance_id = device.balance_id
        
        # return {
        #     "device_id": device_id,
        #     "balance_id": balance_id,
        #     "precision": device.precision if device.precision else 1,
        #     "host": host,
        #     "active": True,
        #     "output": "",
        #     "return_code": 0,
        #     "method": "icmp_ping"
        # }
        
        # Determine ping parameters based on OS
        param = "-n" if platform.system().lower() == "windows" else "-c"

        # Execute ping command
        result = subprocess.run(
            ["ping", param, "1", host],
            capture_output=True,
            text=True,
            timeout=5  # avoid hanging
        )

        reachable = result.returncode == 0

        return {
            "msg": (
                f"Machine connected successfully for balance id {balance_id}"
                if reachable
                else f"Machine is not responding for balance id {balance_id}"
            ),
            "device_id": device_id,
            "balance_id": balance_id,
            "precision": device.precision if device.precision else 1,
            "host": host,
            "active": reachable,
            "output": result.stdout if reachable else result.stderr,
            "return_code": result.returncode,
            "method": "icmp_ping"
        }

    except subprocess.TimeoutExpired:
        balance_id = locals().get('balance_id', 'Unknown')
        return {
            "msg": f"Machine is not responding for balance id {balance_id} - ping timeout",
            "device_id": device_id,
            "balance_id":balance_id,
            "host": host if 'host' in locals() else None,
            "active": False,
            "output": "Ping timeout",
            "error": "Ping command timed out"
        }
    except Exception as e:
        balance_id = locals().get('balance_id', 'Unknown')
        traceback.print_exc()
        return {
            "msg": f"Machine is not responding for balance id {balance_id} - {str(e)}",
            "device_id": device_id,
            "balance_id":balance_id,
            "host": None,
            "active": False,
            "output": f"Error: {str(e)}",
            "error": f"Failed to ping host: {str(e)}"
        }
        
async def fetch_weight_old(request,device_id,db):
    
    """Fetch data from the weight scale via socket connection."""
    s = None
    try:
        device = await db.execute(select(Device).where(Device.id == device_id))
        device = device.scalar_one_or_none()
        if not device:
            raise APIError(status_code=404, detail=f"Device with ID {device_id} not found")

        # Create socket with TCP (most common for scale communication)
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        
        # Set a shorter connection timeout
        s.settimeout(0.5)
        
        try:
            # Connect to the scale
            print(f"Connecting to scale at {device.ip_address}:{device.port}")
            s.connect((device.ip_address, device.port))
            
            # Set a shorter data receive timeout after connection
            s.settimeout(0.5)
            
            # Read data multiple times to ensure we get the latest reading
            max_attempts = 2
            attempt = 0
            decoded_data = ""
            
            while attempt < max_attempts:
                attempt += 1
                print(f"Reading attempt {attempt} of {max_attempts}")
                
                try:
                    # Send request command
                    print("Sending GET_DATA command")
                    s.sendall(b"GET_DATA")
                    
                    # Small delay to ensure request is processed
                    time.sleep(0.2)
                    
                    # Receive data with a small buffer to avoid getting too much data
                    data = s.recv(20)
                    decoded_data = data.decode().strip()
                    print(f"Attempt {attempt} raw data: {decoded_data!r}")
                    
                    # Add delay between attempts to ensure fresh data
                    if attempt < max_attempts:
                        time.sleep(0.5)
                except socket.timeout:
                    print(f"Receive timeout on attempt {attempt}")
                except socket.error as e:
                    print(f"Socket error on attempt {attempt}: {str(e)}")
            
            print(f"Using final raw data: {decoded_data!r}")
            
            # Initialize parts list
            parts = [decoded_data]
            
            if " " in decoded_data:
                parts = [part for part in decoded_data.split(" ") if part]
                print("Split parts:", parts)

            longest_part = max(parts, key=len)
            print("Longest part:", longest_part)

            all_readings = re.findall(r'([0-9]+)', longest_part)
            print(f"All readings found: {all_readings}")
            
            if not all_readings:
                raise APIError(message="No valid weight readings found in scale data",detail="No valid weight readings found in scale data")
            
            
            # Handle different precision formats
            try:
                # Clean the value by keeping only numeric characters
                cleaned_value = all_readings[0]
                print(f"Cleaned Value: {cleaned_value}")
                
                # Strip leading zeros
                cleaned_value = cleaned_value.lstrip('0')
                
                # If the string is empty after stripping zeros, it was all zeros
                if not cleaned_value:
                    weight_value = 0
                else:
                    # Convert to integer first
                    weight_value = int(cleaned_value)
                    
                # Apply division to get the actual weight in kg using the configured divisor
                formatted_weight = weight_value / device.precision
                print(f"Formatted weight: {formatted_weight}")
                
                return {
                    "weight": formatted_weight, 
                    "raw_data": decoded_data,
                    "unit": device.unit, 
                }
            except ValueError as e:
                raise APIError(message="Error parsing scale data",detail=f"Error parsing scale data: {str(e)}")
        except socket.timeout:
            raise APIError(message="Connection to scale timed out",detail="Connection to scale timed out")
    except socket.error as e:
        raise APIError(message="Socket error",detail=f"Socket error: {str(e)}")
    except Exception as e:
        traceback.print_exc()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
                message=f"Failed to fetch weight data: {str(e)}",
                status_code=500,
                error_code="INTERNAL_SERVER_ERROR"
            )
    finally:
        # Ensure socket is properly closed
        if s:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except:
                pass  # Ignore errors during shutdown
            try:
                s.close()
            except:
                pass  # Ignore errors during close



async def fetch_weight(request,device_id,type,db):
    s = None
    try:
        device = await db.execute(select(Device).where(Device.id == device_id))
        device = device.scalar_one_or_none()
        
        
        if not device:
            raise APIError(
                message=f"Device with ID {device_id} not found",
                msg=f"{WEIGHT_CAPTURE_FAILED} - device with ID {device_id} was not found"
            )
            
        balance_id = device.balance_id 
        
        # return {
        #     "device_id": device_id,
        #     "balance_id": balance_id,
        #     "weight": "60.50",
        #     "raw_data": "",
        #     "type": type,
        #     "unit": "g"
        # }
        
        is_wifi = getattr(device, "connected_to_wifi", False)
        print(f"Network type detected: {'WiFi' if is_wifi else 'LAN'} for device {device.id}")
        # Create socket with TCP (most common for scale communication)
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        print(f"Creating socket for {device.ip_address}:{device.port}")
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # 🆕 allow immediate reuse
        print(f"Creating socket for {device.ip_address}:{device.port}")

        
        connect_timeout = 2.0 if is_wifi else 0.5
        per_recv_timeout = 1.5 if is_wifi else 0.3
        s.settimeout(connect_timeout)
        # Connect to the scale
        print(f"Connecting to scale at {device.ip_address}:{device.port}")
        try:
            await asyncio.to_thread(s.connect, (device.ip_address, device.port))
        except Exception as e:
            raise APIError(
                message="Failed to connect to scale. Try again.",
                detail=f"Failed to connect to scale at {device.ip_address}:{device.port} - {str(e)}",
                msg=f"{WEIGHT_CAPTURE_FAILED} for balance id {balance_id} - failed to connect to scale: {str(e)}"
            )
        print(f"Connected to scale at {device.ip_address}:{device.port}")
        # Set a shorter data receive timeout after connection
        s.settimeout(per_recv_timeout)

        decoded_data = ""
        raw_data_buffer = ""

        if is_wifi:
            total_window_seconds = 15.0
            end_time = time.time() + total_window_seconds
            print(f"WiFi read window started for up to {total_window_seconds}s")
            try:
                print("Sending GET_DATA command (WiFi mode)")
                await asyncio.to_thread(s.sendall, b"GET_DATA")
            except Exception:
                pass
            while time.time() < end_time:
                try:
                    data = await asyncio.to_thread(s.recv, 1024)
                    if not data:
                        await asyncio.sleep(0.2)
                        continue
                    chunk = data.decode('utf-8', errors='ignore').strip()
                    raw_data_buffer += chunk
                    print(f"WiFi chunk: {chunk!r}")
                    print(f"Break loop")
                    #break
                    break
                    
                except socket.timeout:
                    await asyncio.sleep(0.2)
                except socket.error as e:
                    print(f"Socket error during WiFi read: {str(e)}")
                    break
        else:
            max_attempts = 2
            attempt = 0
            while attempt < max_attempts:
                attempt += 1
                print(f"Reading attempt {attempt} of {max_attempts}")
                try:
                    print("Sending GET_DATA command")
                    await asyncio.to_thread(s.sendall, b"GET_DATA")
                    # await asyncio.sleep(0.2)
                    data = await asyncio.to_thread(s.recv, 1024)
                    chunk = data.decode('utf-8', errors='ignore').strip()
                    raw_data_buffer += chunk
                    print(f"Attempt {attempt} chunk: {chunk!r}")
                    # if attempt < max_attempts:
                    #     await asyncio.sleep(1.0)
                except socket.timeout:
                    print(f"Receive timeout on attempt {attempt}")
                except socket.error as e:
                    print(f"Socket error on attempt {attempt}: {str(e)}")

        print(f"Raw data buffer: {raw_data_buffer!r}")
        # raw_data_buffer = '$0 00034000$0 00034000$0 00034000'
        # print(f"Raw data buffer (static): {raw_data_buffer!r}")

        # Try to find complete data packets in the buffer
        # Look for patterns that start with control characters and end with \r or \n
        data_packets_all = re.findall(r'\x02[^\x02]*?(?:\x03|\r|\n|$)', raw_data_buffer)
        print("data packets",data_packets_all)

        complete_packets = [p for p in data_packets_all if p.endswith('\x03') or p.endswith('\r') or p.endswith('\n')]

        if complete_packets:
            decoded_data = complete_packets[-1].strip('\x02\x03\r\n\x00')
            print("decoded data else",decoded_data)
        else:
            last_delim_pos = max(raw_data_buffer.rfind('\r'), raw_data_buffer.rfind('\n'))
            trimmed_buffer = raw_data_buffer[: last_delim_pos + 1] if last_delim_pos != -1 else raw_data_buffer
            data_packets_trimmed = re.findall(r'\x02[^\x02]*?(?:\x03|\r|\n)', trimmed_buffer)
            if data_packets_trimmed:
                decoded_data = data_packets_trimmed[-1].strip('\x02\x03\r\n\x00')
                print("decoded data else",decoded_data)
            else:
                decoded_data = trimmed_buffer.strip('\x02\x03\r\n\x00')
                print("decoded data",decoded_data)

        print(f"Using final decoded data: {decoded_data!r}")

        if not decoded_data:
            raise BadRequestAPIError(
                message="No valid data received from scale",
                details={"detail": "No valid data received from scale"},
                
            )

        # Parse the scale data using our comprehensive parser
        weight_value, format_type = parse_scale_data(decoded_data,device)
        print(f"Parsed weight: {weight_value}, format: {format_type}")

        if weight_value == 0.0 and format_type == "unknown":
            raise BadRequestAPIError(
                message="Unable to parse scale data format",
                details={"detail": "Unable to parse scale data format"}
            )

        # Apply division to get the actual weight in kg using the configured divisor
        # formatted_weight = weight_value / config.divisor
        formatted_weight = weight_value 
        # Format weight according to device precision to preserve trailing zeros
        if device.precision is not None and device.precision > 0:
            # Format the weight with the specified number of decimal places as string to preserve trailing zeros
            formatted_weight = f"{formatted_weight:.{int(device.precision)}f}"
        else:
            # If no precision specified, keep as float (convert to string for consistency)
            formatted_weight = str(formatted_weight)
        
        print(f"Formatted weight: {formatted_weight}")
        
        # Validate weight is within device's min/max range
        # Convert formatted_weight to float for comparison
        weight_numeric = float(formatted_weight)
        if type == 'gross_weight':
            if device.minimum_weight is not None and weight_numeric < device.minimum_weight:
                raise BadRequestAPIError(
                    message=f"Weight {formatted_weight} {device.unit} is below operating range weight({device.minimum_weight} {device.unit})",                    msg=f"{WEIGHT_CAPTURE_FAILED} of {type} for balance id {balance_id} - Weight {formatted_weight} {device.unit} is below minimum operating range of {device.minimum_weight} {device.unit}",
                    details={
                        "detail": f"Weight {formatted_weight} {device.unit} is below operating range weight of {device.minimum_weight} {device.unit}",
                        "type": type,
                        "device_id": device_id,
                        "balance_id": balance_id,
                        "weight": formatted_weight,
                        "minimum_weight": device.minimum_weight,
                        "unit": device.unit,
                        "msg":f"Weight {formatted_weight} {device.unit} is below operating range weight of {device.minimum_weight} {device.unit}"
                    }
                )
            
            if device.maximum_weight is not None and weight_numeric > device.maximum_weight:
                raise BadRequestAPIError(
                    message=f"Weight {formatted_weight} {device.unit} exceeds operating range weight({device.maximum_weight} {device.unit})",
                    details={
                        "detail": f"Weight {formatted_weight} {device.unit} exceeds operating range weight of {device.maximum_weight} {device.unit}",
                        "type": type,
                        "device_id": device_id,
                        "balance_id": balance_id,
                        "weight": formatted_weight,
                        "maximum_weight": device.maximum_weight,
                        "unit": device.unit,
                        "msg":f"Weight {formatted_weight} {device.unit} exceeds operating range weight of {device.maximum_weight} {device.unit}"
                    }
                )

        return {
            "msg": f"{WEIGHT_CAPTURED} for balance id {balance_id} ({type}={formatted_weight} {device.unit})",
            "device_id": device_id,
            "balance_id": balance_id,
            "weight": formatted_weight,
            "raw_data": decoded_data,
            "type": type,
            "unit": device.unit
        }
    except socket.error as e:
        await db.rollback()
        balance_id = locals().get('balance_id', 'Unknown')
        weight_type = locals().get('type', None)
        raise APIError(
            message="Socket error",
            detail=f"Socket error: {str(e)}",
            msg=f"{WEIGHT_CAPTURE_FAILED} for balance id {balance_id}{(' (' + str(weight_type) + ')') if weight_type else ''} - socket error: {str(e)}"
        )
    except Exception as e:
        await db.rollback()
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        balance_id = locals().get('balance_id', 'Unknown')
        weight_type = locals().get('type', None)
        raise APIError(
                message="Failed to fetch weight data. Try again",
                details=f"Failed to fetch weight data: {str(e)}",
                status_code=500,
                msg=f"{WEIGHT_CAPTURE_FAILED} for balance id {balance_id}{(' (' + str(weight_type) + ')') if weight_type else ''} - failed to fetch weight data: {str(e)}",
                error_code="INTERNAL_SERVER_ERROR"
            )
        
    finally:
        if s:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except:
                pass
            try:
                s.close()
            except:
                pass
            await asyncio.sleep(0.5)  # 🕐 give OS/device time to release port/session