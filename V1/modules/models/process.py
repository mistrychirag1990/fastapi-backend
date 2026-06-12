from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.types import TIMESTAMP
from V1.utils.db import Base
from datetime import datetime
from datetime import timezone as dt_timezone
from sqlalchemy import Text, Float




class ProcessDetail(Base):
    __tablename__ = "process_details"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    # vehicle_no = Column(String, nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    quantity = Column(Float)

    remarks = Column(String(500))

    created_by = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))

    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc),
                        onupdate=datetime.now(dt_timezone.utc), nullable=False)

    # Relationships
    tenant = relationship("Tenant", backref="process_details")
    material = relationship("Materials", back_populates="process_details")
    driver = relationship("Drivers", back_populates="process_details")
    customer = relationship("Customers", back_populates="process_details")
    vehicle = relationship("Vehicles", back_populates="process_details")
    attachments = relationship("ProcessAttachment", back_populates="process_detail")
    
    # 🔥 FIXED NAME (plural)
    process_weights = relationship(
        "ProcessWeight",
        back_populates="process_detail",
        cascade="all, delete-orphan"
    )

    created_user = relationship(
        "User",
        foreign_keys=[created_by],
        back_populates="process_details_created"
    )
    updated_user = relationship(
        "User",
        foreign_keys=[updated_by],
        back_populates="process_details_updated"
    )

    
    
class ProcessWeight(Base):
    __tablename__ = "process_weights"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    process_detail_id = Column(Integer, ForeignKey("process_details.id"), nullable=False)
    device_id = Column(Integer, ForeignKey("Devices.id"), nullable=False)

    gross_weight = Column(Float)
    tare_weight = Column(Float)
    net_weight = Column(Float)
    uom = Column(String(50))
    capture_time = Column(TIMESTAMP(timezone=True), nullable=True)
    

    created_by = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))

    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc),
                        onupdate=datetime.now(dt_timezone.utc), nullable=False)

    # Relationships
    tenant = relationship("Tenant", backref="process_weights")

    # 🔥 MUST MATCH EXACTLY
    process_detail = relationship(
        "ProcessDetail",
        back_populates="process_weights"
    )

    device = relationship("Device", back_populates="process_weights")

    created_user = relationship(
        "User",
        foreign_keys=[created_by],
        back_populates="process_weights_created"
    )
    updated_user = relationship(
        "User",
        foreign_keys=[updated_by],
        back_populates="process_weights_updated"
    )


class CustomPrefix(Base):
    __tablename__ = "custom_prefix"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    prefix = Column(String(50), nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc),
                        onupdate=datetime.now(dt_timezone.utc), nullable=False)
    
    # Relationships
    tenant = relationship("Tenant", backref="custom_prefix")
    
    
    
class ProcessAttachment(Base):
    __tablename__ = "process_attachments"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    process_detail_id = Column(Integer, ForeignKey("process_details.id"), nullable=False)
    file_path = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc),
                        onupdate=datetime.now(dt_timezone.utc), nullable=False)
    
    # Relationships
    process_detail = relationship("ProcessDetail", back_populates="attachments")