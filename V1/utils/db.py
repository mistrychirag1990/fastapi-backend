from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.ext.declarative import declarative_base
from urllib.parse import quote_plus
from contextlib import asynccontextmanager

class Settings(BaseSettings):
    # Database settings with DB_ prefix to avoid conflicts with system env vars
    DB_HOST: str
    DB_PORT: int
    DB_NAME: str
    DB_USER: str
    DB_PASS: str
    
    ACCESS_TOKEN_EXPIRE_MINUTES: int
    SECRET_KEY: str
    ALGORITHM: str
    REFRESH_TOKEN_EXPIRE_DAYS: int
    USER_DEFAULT_PASSWORD: str
    ENCRYPTION_KEY : str
    
    CAMERA_USER: str
    CAMERA_PASSWORD: str
    
   
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

Base = declarative_base()
try:
    
    password = quote_plus(settings.DB_PASS)  # Encodes '@' as %40
    username = quote_plus(settings.DB_USER)
    
    camera_user = quote_plus(settings.CAMERA_USER)
    camera_password = quote_plus(settings.CAMERA_PASSWORD)
    
    DATABASE_URL = f"postgresql+asyncpg://{username}:{password}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
    # Create async engine
    engine = create_async_engine(DATABASE_URL, future=True) 
    

    # Create async session factory
    AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    



except Exception as e:
    print(f"Failed to connect to database or redis: {str(e)}")
    raise


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_session():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()