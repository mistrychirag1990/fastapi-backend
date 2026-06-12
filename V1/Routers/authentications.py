from fastapi import APIRouter, Depends, Request, Body
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from V1.utils.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from V1.utils.decorators import api_error_handler
from V1.modules.schemas.tenants_and_users import (
    LoginIn,
    RefreshTokenIn,
    ChangePasswordIn,
    ForgotPasswordIn,
    ResetPasswordIn,
)
from V1.controller.authentications import (
    user_login,
    logout,
    refresh_token,
    change_password,
    forgot_password
)
from V1.utils.encryption import decrypt_data


router = APIRouter()
security = HTTPBearer()


@api_error_handler
@router.post("/login")
async def login_router(request: Request, login: LoginIn, db: AsyncSession = Depends(get_db)):
    return await user_login(request, login, db)


@api_error_handler
@router.post("/logout")
async def logout_router(
    request: Request,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    return await logout(request, db)


@api_error_handler
@router.post("/refresh_token")
async def refresh_token_router(
    request: Request,
    refresh_token_data: RefreshTokenIn,
    db: AsyncSession = Depends(get_db)
):
    return await refresh_token(request, refresh_token_data, db)


@api_error_handler
@router.post("/change-password")
async def change_password_router(
    request: Request,
    payload: ChangePasswordIn,
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    return await change_password(request, payload, db)


@api_error_handler
@router.post("/forgot-password")
async def forgot_password_router(
    request: Request,
    payload: ForgotPasswordIn,
    db: AsyncSession = Depends(get_db),
):
    return await forgot_password(request, payload, db)


# @api_error_handler
# @router.post("/reset-password")
# async def reset_password_router(
#     request: Request,
#     payload: ResetPasswordIn,
#     db: AsyncSession = Depends(get_db),
# ):
#     return await reset_password(request, payload, db)


@api_error_handler
@router.post("/decrypt-module-access")
async def decrypt_module_access_router(
    encrypted_data: str = Body(..., embed=True)
):
    """
    Decrypt the encrypted module access data
    
    Request body:
    {
        "encrypted_data": "Z0FBQUFBQm5..."
    }
    """
    try:
        decrypted_data = decrypt_data(encrypted_data)
        return {
            "message": "Decryption successful",
            "data": decrypted_data
        }
    except Exception as e:
        from V1.utils.error_handler import BadRequestAPIError
        raise BadRequestAPIError(
            message="Failed to decrypt module access",
            details=str(e)
        )