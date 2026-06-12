from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, UniqueConstraint, SmallInteger,  ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from V1.utils.db import Base
from datetime import datetime
from datetime import timezone as dt_timezone
from sqlalchemy.types import TIMESTAMP


def _process_detail_created_by_fk():
    from V1.modules.models.process import ProcessDetail
    return [ProcessDetail.created_by]


def _process_detail_updated_by_fk():
    from V1.modules.models.process import ProcessDetail
    return [ProcessDetail.updated_by]


def _process_weight_created_by_fk():
    from V1.modules.models.process import ProcessWeight
    return [ProcessWeight.created_by]


def _process_weight_updated_by_fk():
    from V1.modules.models.process import ProcessWeight
    return [ProcessWeight.updated_by]

class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), nullable=False, unique=True)
    legal_name = Column(String(255))
    trade_name = Column(String(255))
    address_line1 = Column(String(255))
    address_line2 = Column(String(255))
    city = Column(String(100))
    state = Column(String(100))
    country = Column(String(100))
    pincode = Column(String(20))
    timezone = Column(String(100))
    default_language = Column(String(10))
    status = Column(String(30))  # active, suspended, trial, closed
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)


    # Relationships
    subscriptions = relationship("TenantSubscription", back_populates="tenant",cascade="all, delete-orphan")
    roles = relationship("Role", back_populates="tenant",cascade="all, delete-orphan")
    users = relationship("User", back_populates="tenant",cascade="all, delete-orphan")


class TenantSubscription(Base):
    __tablename__ = "tenant_subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    plan_name = Column(String(100))
    max_users = Column(Integer)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    is_auto_renew = Column(Boolean)
    billing_cycle = Column(String(20))  # yearly, monthly
    license_key_hash = Column(String(255))
    status = Column(String(30))  # active, expired, pending_payment
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)


    # Relationships
    tenant = relationship("Tenant", back_populates="subscriptions")


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    code = Column(String(50))  # ADMIN, SUPERVISOR, OPERATOR
    name = Column(String(100))
    description = Column(Text)
    is_system = Column(Boolean)
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)

    # Relationships
    tenant = relationship("Tenant", back_populates="roles")
    users = relationship("User", back_populates="role",cascade="all, delete-orphan")
    role_permissions = relationship("RoleModulePermissions", back_populates="role",cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"))
    username = Column(String(100), nullable=False)
    password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    email = Column(String(255))
    mobile = Column(String(30))
    is_active = Column(Boolean)
    last_login_at =  Column(TIMESTAMP(timezone=True), nullable=True)
    logout_at = Column(TIMESTAMP(timezone=True), nullable=True)
    is_logged_in = Column(Boolean, default=False, nullable=False)
    access_token = Column(String, nullable=True)
    refresh_token = Column(String, nullable=True)
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)


    # Relationships
    tenant = relationship("Tenant", back_populates="users")
    role = relationship("Role", back_populates="users")
    #  ✅ REQUIRED relationships (THIS FIXES YOUR ERROR)
    devices_created = relationship(
        "Device",
        foreign_keys="Device.created_by",
        back_populates="created_user"
    )

    devices_updated = relationship(
        "Device",
        foreign_keys="Device.updated_by",
        back_populates="updated_user"
    )
    
    process_details_created = relationship(
        "ProcessDetail",
        foreign_keys=_process_detail_created_by_fk,
        back_populates="created_user"
    )

    process_details_updated = relationship(
        "ProcessDetail",
        foreign_keys=_process_detail_updated_by_fk,
        back_populates="updated_user"
    )

    process_weights_created = relationship(
        "ProcessWeight",
        foreign_keys=_process_weight_created_by_fk,
        back_populates="created_user"
    )

    process_weights_updated = relationship(
        "ProcessWeight",
        foreign_keys=_process_weight_updated_by_fk,
        back_populates="updated_user"
    )



class Permission(Base):
    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)

    # Relationships
    role_permissions = relationship("RoleModulePermissions", back_populates="permission",cascade="all, delete-orphan")


class Module(Base):
    __tablename__ = "modules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    status = Column(SmallInteger,default=0)  # active, suspended, trial, closed
    actve_permissions = Column(ARRAY(Integer),nullable=True)  # active, suspended, trial, closed
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)
    
    # Relationships
    module_permissions = relationship("RoleModulePermissions", back_populates="module", cascade="all, delete-orphan")

class RoleModulePermissions(Base):
    __tablename__ = "role_permissions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    role_id = Column(Integer, ForeignKey('roles.id', ondelete="CASCADE"), nullable=False)
    module_id = Column(Integer, ForeignKey('modules.id', ondelete="CASCADE"), nullable=False)
    permission_id = Column(Integer, ForeignKey('permissions.id', ondelete="CASCADE"), nullable=False)
    allowed = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)

    
    # ORM relationships
    role = relationship("Role", back_populates="role_permissions")
    module = relationship("Module", back_populates="module_permissions")
    permission = relationship("Permission", back_populates="role_permissions")

   
