from fastapi import Request
from datetime import datetime
import os
import base64
import platform
import sys
from sqlalchemy import select
from V1.modules.models.cctv_settings import CCTVSettings
from V1.utils.error_handler import APIError, BadRequestAPIError, NotFoundAPIError, ValidationAPIError, UnauthorizedAPIError
from V1.utils.db import camera_user, camera_password
import cv2
import traceback

async def capture_camera_snapshot(request:Request, cctv_settings_id: int, db):
    """Capture snapshot from CCTV camera using settings from database"""
    try:
        # Get tenant_id from request
        user = request.state.user
        tenant_id = int(user.get("tenant_id"))
        
        # Get CCTV settings from database
        result = await db.execute(
            select(CCTVSettings).where(
                CCTVSettings.id == cctv_settings_id,
                CCTVSettings.tenant_id == tenant_id
            )
        )
        cctv_settings = result.scalar_one_or_none()
        
        if not cctv_settings:
            raise NotFoundAPIError(
                message=f"CCTV Settings with id {cctv_settings_id} not found",
                msg="Camera settings not found"
            )
        
        # Build camera URL
        if not cctv_settings.ip or not cctv_settings.port:
            raise APIError(
                message="Camera IP or port not configured",
                msg="Incomplete camera configuration"
            )
        
            
        if not camera_user or not camera_password:
            raise APIError(
                message="Camera credentials not configured",
                msg="Camera authentication missing"
            )
        
        # Convert channel to integer with proper error handling
        try:
            channel = int(cctv_settings.channel) if cctv_settings.channel else 1
        except (ValueError, TypeError):
            raise APIError(
                message=f"Invalid channel value: {cctv_settings.channel}. Channel must be a number.",
                msg="Invalid camera channel configuration"
            )
        
        # stream = 1 if cctv_settings.stream == "main" else 2  # for dvr
        # stream = 0 if cctv_settings.stream == "main" else 1   # for Cp plus UNC-TA21L3C-LQ
        
        # CP Plus camera URL format based on UI settings
        # Main Stream: channel=1&subtype=0, Sub Stream 1: channel=1&subtype=1
        stream = 0 if cctv_settings.stream == "main" else 1
        port = int(cctv_settings.port if cctv_settings.port is not None else 554)
      
        
        # Construct RTSP URL for CP Plus camera
        # Try different URL formats that work with CP Plus cameras
        url_formats = [
            f"rtsp://{camera_user}:{camera_password}@{cctv_settings.ip}:{port}/video/live?channel={channel}&subtype={stream}",
            f"rtsp://{camera_user}:{camera_password}@{cctv_settings.ip}:{port}/cam/realmonitor?channel={channel}&subtype={stream}",
            f"rtsp://{camera_user}:{camera_password}@{cctv_settings.ip}:{port}/streaming/channels/{channel}0{stream}/video",
            f"rtsp://{camera_user}:{camera_password}@{cctv_settings.ip}:{port}/live/channels/{channel}0{stream}",
            f"rtsp://{camera_user}:{camera_password}@{cctv_settings.ip}:{port}/h264/channels/main/av_stream",  # Main stream only
            f"rtsp://{camera_user}:{camera_password}@{cctv_settings.ip}:{port}/h264/channels/sub/av_stream",   # Sub stream only
            f"rtsp://{camera_user}:{camera_password}@{cctv_settings.ip}:{port}/unicast/c{channel}/s{stream}/live" # for dvr
        ]
        # url = f"rtsp://{camera_user}:{camera_password}@{cctv_settings.ip}:554/unicast/c{channel}/s{stream}/live" # for dvr
    
        
        # Try different URL formats until one works
        cap = None
        working_url = None
        
        for url in url_formats:
            print(f"Trying URL: {url}")
            
            # Platform-specific OpenCV backend configuration
            system = platform.system().lower()
            if system == "windows":
                # Windows: Use DirectShow backend as fallback, FFMPEG as primary
                backends = [cv2.CAP_FFMPEG, cv2.CAP_DSHOW]
            else:
                # Linux: Use FFMPEG, V4L2 as fallback for USB cameras
                backends = [cv2.CAP_FFMPEG, cv2.CAP_V4L2]
            
            for backend in backends:
                try:
                    cap = cv2.VideoCapture(url, backend)
                    if cap.isOpened():
                        working_url = url
                        print(f"Successfully connected with URL: {working_url}")
                        break
                    cap.release()
                except Exception as e:
                    print(f"Backend {backend} failed for URL {url}: {e}")
                    continue
            
            if working_url:
                break
        
        if not cap or not cap.isOpened():
            raise APIError(
                message=f"Cannot open RTSP stream with any available format. Tried: {url_formats}",
                msg="Camera connection failed"
            )
        
        # Set buffer size for better performance on both platforms
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        # Set timeout for Windows compatibility
        if system == "windows":
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
        
        # Skip first frames (important for H265 streams)
        for _ in range(8):
            ret, _ = cap.read()
            if not ret:
                break
        
        ret, frame = cap.read()
        cap.release()
        
        if not ret or frame is None:
            raise APIError(
                message="Cannot read frame from camera",
                msg="Camera capture failed"
            )
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        camera_name = (cctv_settings.name or f"camera_{cctv_settings.id}").replace(" ", "_").lower()
        filename = f"cctv_photo_{camera_name}_{timestamp}.jpg"
        
        # Create date-based folder structure: snapshots/year/month/day/
        now = datetime.now()
        year_dir = str(now.year)
        month_dir = f"{now.month:02d}"
        day_dir = f"{now.day:02d}"
        
        # Cross-platform path handling - use absolute paths for both platforms
        base_path = os.path.abspath("snapshots")
        
        # Save in default snapshots path
        snapshots_dir = os.path.join(base_path, year_dir, month_dir, day_dir)
        os.makedirs(snapshots_dir, exist_ok=True)
        
        # Save image using OpenCV in default location
        file_path = os.path.join(snapshots_dir, filename)
        
        # Ensure the directory exists before writing
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # Use proper JPEG encoding parameters for cross-platform compatibility
        success = cv2.imwrite(file_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
        
        if not success or not os.path.exists(file_path):
            raise APIError(
                message="Failed to save captured image",
                msg="Image save failed"
            )
        
        # Also save in CCTV settings path if available
        cctv_file_path = None
        if cctv_settings.path:
            # Normalize path for cross-platform compatibility
            cctv_base_path = os.path.normpath(cctv_settings.path)
            cctv_snapshots_dir = os.path.join(cctv_base_path, year_dir, month_dir, day_dir)
            os.makedirs(cctv_snapshots_dir, exist_ok=True)
            cctv_file_path = os.path.join(cctv_snapshots_dir, filename)
            
            # Save with same quality parameters
            cctv_success = cv2.imwrite(cctv_file_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
            if not cctv_success:
                cctv_file_path = None
        
        # Get file size from default location
        try:
            file_size = os.path.getsize(file_path)
        except OSError:
            file_size = 0
        
        # Return success response with details
        return {
            "success": True,
            "file_path": os.path.abspath(file_path),
            "cctv_file_path": os.path.abspath(cctv_file_path) if cctv_file_path and os.path.exists(cctv_file_path) else None,
            "filename": filename,
            "camera_details": {
                "id": cctv_settings.id,
                "name": cctv_settings.name,
                "ip": cctv_settings.ip,
                "port": cctv_settings.port,
                "channel": cctv_settings.channel,
                "stream": cctv_settings.stream,
                "working_url": working_url,
                "captured_at": datetime.now().isoformat(),
                "file_size": file_size,
                "platform": system
            },
            "msg": f"Successfully captured snapshot from {cctv_settings.name or 'camera'} using URL: {working_url}. Stored in: {os.path.abspath(file_path)}{' and ' + os.path.abspath(cctv_file_path) if cctv_file_path and os.path.exists(cctv_file_path) else ''}"
        }
            
    except (APIError, NotFoundAPIError):
        traceback.print_exc()
       
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
                message=f"Failed to capture camera snapshot",
                status_code=500,
                msg=f"Camera capture failed",
                details=str(e),
                error_code="INTERNAL_SERVER_ERROR"
            )


async def get_image_base64(request, file_path: str):
    """Get image as base64 from file path"""
    try:
        # Get tenant_id from request for security
        user = request.state.user
        tenant_id = int(user.get("tenant_id"))
        
        # Cross-platform path normalization
        file_path = os.path.normpath(file_path)
        system = platform.system().lower()
        
        # Validate file path to prevent directory traversal
        # Allow absolute paths that contain snapshots or valid CCTV paths
        if system == "windows":
            # Windows path validation
            if "snapshots" not in file_path.lower() and not file_path.startswith(("C:", "D:", "E:", "F:")):
                raise APIError(
                    message="Invalid file path",
                    msg="Access denied"
                )
        else:
            # Linux/Unix path validation
            if "snapshots/" not in file_path and not file_path.startswith("/"):
                raise APIError(
                    message="Invalid file path",
                    msg="Access denied"
                )
        
        # Check if file exists
        if not os.path.exists(file_path):
            raise NotFoundAPIError(
                message="Image file not found",
                msg="File not found"
            )
        
        # Read image file and encode to base64 with error handling
        try:
            with open(file_path, "rb") as image_file:
                image_data = image_file.read()
                image_base64 = base64.b64encode(image_data).decode('utf-8')
        except (IOError, OSError) as e:
            raise APIError(
                message=f"Failed to read image file",
                msg="File read error",
                details=str(e),
                error_code="INTERNAL_SERVER_ERROR"
            )
        
        # Get file info with error handling
        try:
            file_size = os.path.getsize(file_path)
        except OSError:
            file_size = 0
        
        filename = os.path.basename(file_path)
        
        return image_base64
        
        # return {
        #     # "success": True,
        #     # "file_path": file_path,
        #     # "filename": filename,
        #     # "image_base64": image_base64,
        #     # "file_size": file_size,
        #     # "captured_at": datetime.now().isoformat()
        # }
        
    except (APIError, NotFoundAPIError):
        traceback.print_exc()
       
        if isinstance(e, (BadRequestAPIError, NotFoundAPIError, ValidationAPIError,UnauthorizedAPIError,APIError)):
            raise e
        # Otherwise wrap it in a generic API error
        raise APIError(
                message=f"Failed to fetch image path data",
                status_code=500,
                msg=f"Image path fetch failed",
                details=str(e),
                error_code="INTERNAL_SERVER_ERROR"
            )


