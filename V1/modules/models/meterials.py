from sqlalchemy import Column, Integer, String, Boolean, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.types import TIMESTAMP
from V1.utils.db import Base
from datetime import datetime
from datetime import timezone as dt_timezone


class Materials(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    material_code = Column(String(50))
    name = Column(String(255))
    description = Column(Text)
    uom = Column(String(20))  # MT, KG, BAG
    is_batch_weighing_allowed = Column(Boolean)
    is_active = Column(Boolean)
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)

    # Relationships
    tenant = relationship("Tenant", backref="materials")
    process_details = relationship("ProcessDetail", back_populates="material")
