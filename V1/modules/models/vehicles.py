from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.types import TIMESTAMP
from V1.utils.db import Base
from datetime import datetime
from datetime import timezone as dt_timezone


class Vehicles(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    vehicle_no = Column(String(50), nullable=False)
    customer_id = Column(Integer)
    vehicle_type = Column(String(50))
    last_known_tare_weight = Column(Float)
    last_tare_date = Column(DateTime)
    is_blacklisted = Column(Boolean)
    is_active = Column(Boolean)
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)

    # Relationships
    tenant = relationship("Tenant", backref="vehicles")
    # customer = relationship("Customers", backref="vehicles")
    tare_history = relationship("VehicleTareHistory", back_populates="vehicle", cascade="all, delete-orphan")
    process_details = relationship("ProcessDetail", back_populates="vehicle", cascade="all, delete-orphan")


class VehicleTareHistory(Base):
    __tablename__ = "vehicle_tare_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    tare_weight = Column(Float)
    recorded_at = Column(DateTime)
    recorded_by_user_id = Column(Integer, ForeignKey("users.id"))
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=False)
    quantity = Column(Float)

    source = Column(String(50))  # manual, indicator, import
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)

    
    # Relationships
    tenant = relationship("Tenant", backref="vehicle_tare_history")
    vehicle = relationship("Vehicles", back_populates="tare_history")
    recorded_by = relationship("User", backref="vehicle_tare_records")


# class VehicleProcess(Base):
#     __tablename__ = "vehicle_process"
    
#     id = Column(Integer, primary_key=True, autoincrement=True)
#     tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
#     vehicle_tare_history_id = Column(Integer, ForeignKey("vehicle_tare_history.id"), nullable=False)
    
#     gross_weight = Column(Float)
    
    
#     created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
#     updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)
    
    
#     # Relationships
#     tenant = relationship("Tenant", backref="vehicle_process")
#     vehicle_tare_history = relationship("VehicleTareHistory", backref="vehicle_process")
#     material = relationship("Materials", backref="vehicle_process")