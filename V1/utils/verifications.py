from passlib.context import CryptContext
from datetime import datetime, timedelta
from typing import Optional
from jose import jwt
from fastapi import HTTPException
from V1.utils.db import settings
from pydantic import BaseModel
from datetime import timezone
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        # Use minutes as the config name indicates
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_password_reset_token(username: str) -> str:
    """
    Create a password reset token with 24-hour expiration
    
    Args:
        username: The username to encode in the token
        
    Returns:
        Encrypted JWT token containing username and expiration
    """
    expire = datetime.now(timezone.utc) + timedelta(hours=24)
    to_encode = {
        "sub": username,
        "type": "password_reset",
        "exp": expire
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def verify_password_reset_token(token: str) -> dict:
    """
    Verify and decode password reset token
    
    Args:
        token: The JWT token to verify
        
    Returns:
        Dictionary containing username and token type
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        from jose import JWTError
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        token_type: str = payload.get("type")
        
        if username is None or token_type != "password_reset":
            raise HTTPException(
                status_code=401,
                detail="Invalid password reset token"
            )
        
        return {"username": username, "type": token_type}
        
    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired password reset token"
        )