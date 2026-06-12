from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.types import TIMESTAMP
from V1.utils.db import Base
from datetime import datetime
from datetime import timezone as dt_timezone
from sqlalchemy import Text, Float


class Device(Base):
    __tablename__ = "Devices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    make = Column(String, nullable=True)   # NOT NULL
    model_no = Column(String, nullable=True)   # NOT NULL
    balance_id = Column(String, nullable=True)  # allow_null
    machine_no = Column(String, nullable=True)
    capacity = Column(Float, nullable=True)
    unit = Column(String, nullable=True)
    area = Column(String, nullable=True)
    string_length = Column(Integer, nullable=True)
    start_index = Column(Integer, nullable=True)
    end_index = Column(Integer, nullable=True)
    precision = Column(Float, nullable=True)
    division_by = Column(Float, nullable=True)
    ip_address = Column(String, nullable=True)
    minimum_weight = Column(Float, nullable=True)
    minimum_weight_unit = Column(String, nullable=True)
    maximum_weight = Column(Float, nullable=True)
    maximum_weight_unit = Column(String, nullable=True)
    least_count = Column(Float, nullable=True)   
    port = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    connected_to_wifi = Column(Boolean, default=False, nullable=True)  # WiFi connection status

    # Timestamps
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)

    # Foreign keys
    created_by = Column(Integer, ForeignKey('users.id',ondelete="CASCADE"), nullable=True)
    updated_by = Column(Integer, ForeignKey('users.id',ondelete="CASCADE"), nullable=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    
    # ORM relationships
    created_user = relationship("User", foreign_keys=[created_by], back_populates="devices_created")
    updated_user = relationship("User", foreign_keys=[updated_by], back_populates="devices_updated")
    tenant = relationship("Tenant", backref="devices")
    process_weights = relationship("ProcessWeight", back_populates="device")
    