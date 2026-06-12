"""
Encryption utilities for sensitive data
"""
import base64
import json
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
# from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
from cryptography.hazmat.backends import default_backend
from V1.utils.db import settings

# def get_encryption_key():
#     """
#     Generate encryption key from SECRET_KEY
#     """
#     # Use PBKDF2 to derive a key from the SECRET_KEY
#     kdf = PBKDF2(
#         algorithm=hashes.SHA256(),
#         length=32,
#         salt=b'truck_weight_salt',  # Use a fixed salt or store it securely
#         iterations=100000,
#         backend=default_backend()
#     )
#     key = base64.urlsafe_b64encode(kdf.derive(settings.SECRET_KEY.encode()))
#     return key

# def encrypt_data(data: dict) -> str:
#     """
#     Encrypt dictionary data and return base64 encoded string
    
#     Args:
#         data: Dictionary to encrypt
        
#     Returns:
#         Base64 encoded encrypted string
#     """
#     try:
#         # Convert dict to JSON string
#         json_data = json.dumps(data)
        
#         # Get encryption key
#         key = get_encryption_key()
#         fernet = Fernet(key)
        
#         # Encrypt the data
#         encrypted_data = fernet.encrypt(json_data.encode())
        
#         # Return base64 encoded string
#         return base64.urlsafe_b64encode(encrypted_data).decode()
#     except Exception as e:
#         raise Exception(f"Encryption failed: {str(e)}")

# def decrypt_data(encrypted_string: str) -> dict:
#     """
#     Decrypt base64 encoded string and return dictionary
    
#     Args:
#         encrypted_string: Base64 encoded encrypted string
        
#     Returns:
#         Decrypted dictionary
#     """
#     try:
#         # Decode base64
#         encrypted_data = base64.urlsafe_b64decode(encrypted_string.encode())
        
#         # Get encryption key
#         key = get_encryption_key()
#         fernet = Fernet(key)
        
#         # Decrypt the data
#         decrypted_data = fernet.decrypt(encrypted_data)
        
#         # Convert JSON string back to dict
#         return json.loads(decrypted_data.decode())
#     except Exception as e:
#         raise Exception(f"Decryption failed: {str(e)}")

from cryptography.fernet import Fernet
import json
import os


encryption_key = settings.ENCRYPTION_KEY

if not encryption_key:
    raise ValueError("ENCRYPTION_KEY missing from environment variables")

cipher = Fernet(encryption_key.encode())

# -----------------------------
# Encrypt Python dict or list
# -----------------------------
def encrypt_data(data):
    """
    Encrypts any JSON-serializable data (dict, list, string)
    """
    json_string = json.dumps(data)  # convert to JSON string
    encrypted_bytes = cipher.encrypt(json_string.encode())
    return encrypted_bytes.decode()   # convert to string for API response


# -----------------------------
# Decrypt to Python dict
# -----------------------------
def decrypt_data(encrypted_string):
    """
    Decrypts encrypted string and returns Python object
    """
    decrypted_bytes = cipher.decrypt(encrypted_string.encode())
    json_string = decrypted_bytes.decode()
    return json.loads(json_string)

