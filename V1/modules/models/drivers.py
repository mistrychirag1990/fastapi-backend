from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.types import TIMESTAMP
from V1.utils.db import Base
from datetime import datetime
from datetime import timezone as dt_timezone


class Drivers(Base):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    driver_code = Column(String(50))
    name = Column(String(255))
    mobile = Column(String(30))
    license_no = Column(String(100))
    customer_id = Column(Integer, ForeignKey("customers.id"))
    is_active = Column(Boolean)
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)

    # Relationships
    tenant = relationship("Tenant", backref="drivers")
    customer = relationship("Customers", backref="drivers")
    process_details = relationship("ProcessDetail", back_populates="driver")