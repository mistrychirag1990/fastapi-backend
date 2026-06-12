import logging
import os
import functools
import boto3
import botocore
from datetime import datetime
from logging.handlers import RotatingFileHandler
from logging import Handler
from pathlib import Path
from fastapi import Request
import time
import traceback
from V1.utils.db import settings

import queue
import threading
from datetime import timezone
import json
import random

# Create a global queue for S3 log messages
s3_log_queue = queue.Queue(maxsize=10000)

# Flag to control the worker thread
s3_worker_running = False

# In-memory buffer for logs before uploading to S3
# Structure: {'access': {'YYYY/MM/DD': [logs]}, 'error': {'YYYY/MM/DD': [logs]}}
s3_log_buffer = {'access': {}, 'error': {}}

# Rate limiting parameters
S3_UPLOAD_INTERVAL = 60  # seconds between uploads
S3_MAX_RETRIES = 5
S3_INITIAL_BACKOFF = 1  # seconds
S3_MAX_JITTER = 0.5  # seconds

# Last upload timestamp
last_upload_time = 0

def s3_log_worker():
    """Worker thread to process S3 log messages in the background"""
    global last_upload_time
    
    while s3_worker_running:
        try:
            # Get log messages from queue and add to buffer
            try:
                # Get messages without blocking for too long
                for _ in range(100):  # Process up to 100 messages per cycle
                    try:
                        item = s3_log_queue.get(block=True, timeout=0.1)
                        handler_type, record = item
                        
                        # Format the log message
                        if handler_type == 'access':
                            log_message = access_formatter.format(record)
                        elif handler_type == 'error':
                            log_message = error_formatter.format(record)
                        else:
                            continue
                        
                        # Get date for organizing logs
                        now = datetime.now(timezone.utc)
                        date_key = f"{now.strftime('%Y')}/{now.strftime('%m')}/{now.strftime('%d')}"
                        
                        # Add to buffer
                        if date_key not in s3_log_buffer[handler_type]:
                            s3_log_buffer[handler_type][date_key] = []
                        
                        s3_log_buffer[handler_type][date_key].append(log_message)
                        
                        # Mark task as done
                        s3_log_queue.task_done()
                    except queue.Empty:
                        break
            except queue.Empty:
                pass
            
            # Check if it's time to upload logs to S3
            current_time = time.time()
            if current_time - last_upload_time >= S3_UPLOAD_INTERVAL and any(
                logs for log_type in s3_log_buffer.values() for logs in log_type.values()
            ):
                # _upload_logs_to_s3()
                last_upload_time = current_time
            
            # Sleep a bit to avoid high CPU usage
            time.sleep(1)
        except Exception as e:
            print(f"Error in S3 log worker: {e}")
            time.sleep(5)  # Sleep longer on error

def _upload_logs_to_s3():
    """Upload buffered logs to S3 with rate limiting and retries"""
    # Create a local copy of the buffer and clear the global one
    buffer_to_upload = {
        'access': {},
        'error': {}
    }
    
    # Copy and clear the global buffer (thread-safe since only one worker thread)
    for log_type in ['access', 'error']:
        for date_key, logs in s3_log_buffer[log_type].items():
            if logs:  # Only copy non-empty log lists
                buffer_to_upload[log_type][date_key] = logs.copy()
                s3_log_buffer[log_type][date_key] = []
    
    if not any(logs for log_type in buffer_to_upload.values() for logs in log_type.values()):
        return  # Nothing to upload
    
    # Log the upload attempt with counts
    total_access_logs = sum(len(logs) for logs in buffer_to_upload['access'].values())
    total_error_logs = sum(len(logs) for logs in buffer_to_upload['error'].values())
    print(f"\n[S3 UPLOAD] Attempting to upload {total_access_logs} access logs and {total_error_logs} error logs to S3")
    
    try:
        # Initialize S3 client
        s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION
        )
        bucket_name = settings.S3_BUCKET_NAME
        
        # Upload access logs
        _upload_log_type_to_s3(s3_client, bucket_name, 'access', buffer_to_upload['access'])
        
        # Upload error logs
        _upload_log_type_to_s3(s3_client, bucket_name, 'error', buffer_to_upload['error'])
        
        print(f"[S3 UPLOAD] Successfully uploaded logs to S3")
        
    except Exception as e:
        print(f"Failed to upload logs to S3: {e}")
        # On failure, put logs back in the buffer for retry
        for log_type in ['access', 'error']:
            for date_key, logs in buffer_to_upload[log_type].items():
                if logs:
                    if date_key not in s3_log_buffer[log_type]:
                        s3_log_buffer[log_type][date_key] = []
                    s3_log_buffer[log_type][date_key].extend(logs)

def _upload_log_type_to_s3(s3_client, bucket_name, log_type, date_logs):
    """Upload logs of a specific type to S3 with retries and backoff"""
    log_folder = f"{settings.S3_DIRECTORY}/logs/{log_type}-logs/"
    
    for date_key, logs in date_logs.items():
        if not logs:
            continue
            
        log_file_name = f"{log_folder}{date_key}_{log_type}_log.txt"
        log_content = "\n".join(logs)
        
        print(f"[S3 UPLOAD] Uploading {len(logs)} {log_type} logs to {log_file_name}")
        
        # Try to append to existing file with retries and backoff
        for attempt in range(S3_MAX_RETRIES):
            try:
                # Check if file exists and get its content
                try:
                    response = s3_client.get_object(Bucket=bucket_name, Key=log_file_name)
                    existing_content = response['Body'].read().decode('utf-8')
                    updated_content = existing_content + "\n" + log_content
                    print(f"[S3 UPLOAD] Appending to existing file, new size: {len(updated_content)} bytes")
                except botocore.exceptions.ClientError as e:
                    if e.response['Error']['Code'] == 'NoSuchKey':
                        updated_content = log_content
                        print(f"[S3 UPLOAD] Creating new file with {len(updated_content)} bytes")
                    else:
                        raise
                
                # Upload with retries
                s3_client.put_object(
                    Bucket=bucket_name,
                    Key=log_file_name,
                    Body=updated_content,
                    ContentType='text/plain'
                )
                
                print(f"[S3 UPLOAD] Successfully uploaded {log_type} logs to {log_file_name}")
                
                # If successful, break the retry loop
                break
                
            except botocore.exceptions.ClientError as e:
                # Check if we hit rate limits
                if e.response['Error']['Code'] in ['ThrottlingException', 'RequestLimitExceeded', 'SlowDown']:
                    if attempt < S3_MAX_RETRIES - 1:  # Don't sleep on the last attempt
                        # Calculate backoff with exponential increase and jitter
                        backoff = min(S3_INITIAL_BACKOFF * (2 ** attempt), 60)  # Cap at 60 seconds
                        jitter = random.uniform(0, S3_MAX_JITTER)
                        sleep_time = backoff + jitter
                        
                        print(f"S3 rate limit hit, backing off for {sleep_time:.2f} seconds")
                        time.sleep(sleep_time)
                    else:
                        # On final attempt failure, put logs back in buffer
                        if date_key not in s3_log_buffer[log_type]:
                            s3_log_buffer[log_type][date_key] = []
                        s3_log_buffer[log_type][date_key].extend(logs)
                        print(f"Failed to upload {log_type} logs after {S3_MAX_RETRIES} attempts")
                else:
                    # For other errors, also put logs back in buffer
                    if date_key not in s3_log_buffer[log_type]:
                        s3_log_buffer[log_type][date_key] = []
                    s3_log_buffer[log_type][date_key].extend(logs)
                    print(f"S3 error: {e}")
                    break

# Start the worker thread
def start_s3_log_worker():
    global s3_worker_running, last_upload_time
    s3_worker_running = True
    last_upload_time = time.time()  # Initialize the upload timer
    thread = threading.Thread(target=s3_log_worker, daemon=True)
    thread.start()
    return thread

class S3AccessLogHandler(Handler):
    def __init__(self):
        super().__init__()
        # Start the worker thread if not already running
        global s3_worker_running
        if not s3_worker_running:
            start_s3_log_worker()
    
    def emit(self, record):
        try:
            # Add to queue for background processing
            s3_log_queue.put(('access', record), block=False)
        except queue.Full:
            print("S3 log queue is full, dropping access log message")

class S3ErrorLogHandler(Handler):
    def __init__(self):
        super().__init__()
        # Start the worker thread if not already running
        global s3_worker_running
        if not s3_worker_running:
            start_s3_log_worker()
    
    def emit(self, record):
        try:
            # Add to queue for background processing
            s3_log_queue.put(('error', record), block=False)
        except queue.Full:
            print("S3 log queue is full, dropping error log message")

# Create logs directory if it doesn't exist
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

# Configure access logger
access_logger = logging.getLogger('access_logger')
access_logger.setLevel(logging.INFO)

# Start the S3 log worker thread
start_s3_log_worker()

# File handler for access logs
access_file_handler = RotatingFileHandler(
    'logs/access.log',
    maxBytes=10485760,  # 10MB
    backupCount=10
)
access_formatter = logging.Formatter(
    '%(asctime)s || Request ID: %(request_id)s || Request Method: %(method)s || Request Path: %(url)s || Accessed by: %(ip)s || X-API Key: %(api_key)s || Status Code: %(status)s || Time taken: %(duration).2f ms'
)
access_file_handler.setFormatter(access_formatter)
access_logger.addHandler(access_file_handler)

# S3 handler for access logs
s3_access_handler = S3AccessLogHandler()
s3_access_handler.setFormatter(access_formatter)
access_logger.addHandler(s3_access_handler)

# Configure error logger
error_logger = logging.getLogger('error_logger')
error_logger.setLevel(logging.ERROR)

# File handler for error logs
error_file_handler = RotatingFileHandler(
    'logs/error.log',
    maxBytes=10485760,  # 10MB
    backupCount=10
)
error_formatter = logging.Formatter(
    '%(asctime)s || ERROR || Request ID: %(request_id)s || [%(module)s] || Message: %(message)s || Request Path: %(endpoint)s || X-API Key: %(api_key)s || Accessed by: %(ip)s || Stack Trace:\n%(stack_trace)s'
)
error_file_handler.setFormatter(error_formatter)
error_logger.addHandler(error_file_handler)

# S3 handler for error logs
s3_error_handler = S3ErrorLogHandler()
s3_error_handler.setFormatter(error_formatter)
error_logger.addHandler(s3_error_handler)

def log_request(request, response, duration, error=None):
    """Log API request details to access log"""
    api_key = request.headers.get('x-api-key', 'no-key')
    request_id = getattr(request.state, 'request_id', request.headers.get('X-Request-ID', 'no-id'))
    error_msg = f" | Error: {str(error)}" if error else ""
    
    access_logger.info('', extra={
        'method': request.method,
        'url': request.url.path,
        'status': getattr(response, 'status_code', 500 if error else 200),
        'duration': duration * 1000,  # Convert to milliseconds
        'ip': request.client.host if request.client else 'unknown',
        'api_key': api_key,
        'error_msg': error_msg,
        'request_id': request_id
    })

def log_error(request, error, stack_trace=None, endpoint=None):
    """Log error details to error log"""
    api_key = request.headers.get('x-api-key', 'no-key')
    request_id = getattr(request.state, 'request_id', request.headers.get('X-Request-ID', 'no-id'))
    error_logger.error(str(error), extra={
        'stack_trace': stack_trace or '',
        'api_key': api_key,
        'endpoint': endpoint or request.url.path,
        'error_type': error.__class__.__name__,
        'method': request.method,
        'ip': request.client.host if request.client else 'unknown',
        'request_id': request_id,
        'timestamp': datetime.now(timezone.utc).isoformat()
    })

# The error_handler decorator has been replaced by api_error_handler in decorators.py
# This is kept here as a reference but should not be used in new code

# def error_handler(func):
#     """Decorator to catch and log exceptions from router/controller functions"""
#     @functools.wraps(func)
#     async def wrapper(*args, **kwargs):
#         # Find the request object in args or kwargs
#         request = next((arg for arg in args if isinstance(arg, Request)), 
#                        kwargs.get('request'))
#         
#         if not request:
#             return await func(*args, **kwargs)
#             
#         start_time = time.time()
#         try:
#             response = await func(*args, **kwargs)
#             duration = time.time() - start_time
#             log_request(request, response, duration)
#             return response
#         except Exception as e:
#             duration = time.time() - start_time
#             stack_trace = traceback.format_exc()
#             
#             # Log in both access and error logs
#             log_request(request, None, duration, error=e)
#             log_error(
#                 request=request,
#                 error=e,
#                 stack_trace=stack_trace,
#                 endpoint=f"{func.__module__}.{func.__name__}"
#             )
#             raise
#     
#     return wrapper