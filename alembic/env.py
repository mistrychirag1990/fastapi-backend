from logging.config import fileConfig
from sqlalchemy import create_engine, pool
from alembic import context
from V1.utils.db import Base, settings,username,password
from V1.modules.models.tenants_and_user import *   # This imports the entire models module
from V1.modules.models.customers import *   # This imports the customer model
from V1.modules.models.drivers import *   # This imports the drivers model
from V1.modules.models.vehicles import *   # This imports the vehicles model
from V1.modules.models.meterials import *   # This imports the materials model
from V1.modules.models.device import *   # This imports the device model
from V1.modules.models.process import *   # This imports the process model
from V1.modules.models.cctv_settings import *   # This imports the cctv settings model
from V1.modules.models.audit import *   # This imports the audit model

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

DATABASE_URL = f"postgresql://{username}:{password}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"

def run_migrations_offline():
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    connectable = create_engine(
        DATABASE_URL,  # Use the same URL as offline mode
        poolclass=pool.NullPool
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
