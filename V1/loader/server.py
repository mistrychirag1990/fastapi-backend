from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import ValidationError
from V1.utils.error_handler import (
    validation_exception_handler,
    http_exception_handler,
    api_error_handler,
    pydantic_validation_handler,
    unhandled_exception_handler,
)
import os
from V1.utils.error_handler import APIError
from V1.middleware.auth_middleware import AuthTokenDecodeMiddleware
from V1.middleware.logging_middleware import LoggingMiddleware
from V1.middleware.response_middleware import ResponseFormatterMiddleware
from V1.middleware.error_middleware import ErrorHandlingMiddleware
from V1.utils.seeders import seeder_intial_data
from V1.utils.db import AsyncSessionLocal
from V1.Routers import tenants, users, authentications, roles, modules, customers, drivers, meterials,rights,permissions,devices,vehicles,wscale_machine,process,audit,dashboard,custom_prefix,cctv_settings,camera_capture
from V1.utils.cron_setup import setup_backup_cron

app = FastAPI(
    title="Truck Weight Capture API", 
    swagger_ui_parameters={"displayRequestDuration": True},
    docs_url="/docs", 
    openapi_url="/openapi.json"
)

# Add health check endpoint
@app.get("/", include_in_schema=False)
async def health_check():
    from datetime import datetime, timezone
    return {"status": 1, "data": {"message": "Service is healthy", "timestamp": datetime.now(timezone.utc).isoformat()}}

# Startup event to seed initial data (optional, controlled by RUN_SEEDER env var)
@app.on_event("startup")
async def seed_data_on_startup():
    if os.getenv("RUN_SEEDER", "false").lower() == "true":
        async with AsyncSessionLocal() as db:
            await seeder_intial_data(db)
            
# Startup event to setup backup cron job (always runs)
@app.on_event("startup")
async def setup_cron_on_startup():
    try:
        setup_backup_cron()
    except Exception as e:
        print(f"Warning: Failed to setup backup cron job: {e}")

@app.get("/test", include_in_schema=False)
async def test_endpoint():
    return {"message": "Test endpoint working"}

app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(APIError, api_error_handler)
app.add_exception_handler(ValidationError, pydantic_validation_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)


# IMPORTANT: Middlewares execute in REVERSE order of how they are added
# The LAST middleware added is the OUTERMOST (executes first for incoming requests)
# Request flow: AuthTokenDecodeMiddleware -> ErrorHandlingMiddleware -> ResponseFormatterMiddleware -> LoggingMiddleware -> Handler
# Response flow: LoggingMiddleware -> ResponseFormatterMiddleware -> ErrorHandlingMiddleware -> AuthTokenDecodeMiddleware
app.add_middleware(LoggingMiddleware)  # Innermost - needs user data already set by auth
app.add_middleware(ResponseFormatterMiddleware)
app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(AuthTokenDecodeMiddleware)  # Outermost - must run FIRST to set request.state.user

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # You can restrict to specific origins in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(authentications.router,prefix="/api/v1/auth",tags=["Authentications"])
app.include_router(modules.router,prefix="/api/v1/modules",tags=["Modules"])
app.include_router(rights.router,prefix="/api/v1/role-permissions",tags=["Rights"])
app.include_router(permissions.router,prefix="/api/v1/permissions",tags=["Permissions"])
app.include_router(tenants.router,prefix="/api/v1/tenants",tags=["Tenants"])
app.include_router(users.router,prefix="/api/v1/users",tags=["Users"])
app.include_router(roles.router,prefix="/api/v1/roles",tags=["Roles"])
app.include_router(customers.router,prefix="/api/v1/customers",tags=["Customers"])
app.include_router(drivers.router,prefix="/api/v1/drivers",tags=["Drivers"])
# app.include_router(vehicles.router,prefix="/api/v1/vehicles",tags=["Vehicles"])
app.include_router(meterials.router,prefix="/api/v1/meterials",tags=["Meterials"])
app.include_router(devices.router,prefix="/api/v1/devices",tags=["Devices"])
app.include_router(vehicles.router,prefix="/api/v1/vehicles",tags=["Vehicles"])
app.include_router(wscale_machine.router,prefix="/api/v1/wscale-machine",tags=["Wscale Machine"])
app.include_router(custom_prefix.router,prefix="/api/v1/custom-prefix",tags=["Custom Prefix"])
app.include_router(process.router,prefix="/api/v1/process",tags=["Process"])
app.include_router(audit.router,prefix="/api/v1/audit",tags=["Audit"])
app.include_router(dashboard.router,prefix="/api/v1/dashboard",tags=["Dashboard"])
app.include_router(cctv_settings.router,prefix="/api/v1/cctv-settings",tags=["CCTV Settings"])
app.include_router(camera_capture.router,prefix="/api/v1/camera",tags=["Camera Capture"])






