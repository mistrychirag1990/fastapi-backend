from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.types import TIMESTAMP
from V1.utils.db import Base
from datetime import datetime
from datetime import timezone as dt_timezone



class CCTVSettings(Base):
    __tablename__ = "cctv_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    stream = Column(String(255), default="main")
    channel = Column(Integer)
    name = Column(String(255))
    ip = Column(String(255))
    port = Column(String(255))
    path = Column(String(255))
     
    
    created_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), default=datetime.now(dt_timezone.utc), onupdate=datetime.now(dt_timezone.utc), nullable=False)
    
    # Relationships
    tenant = relationship("Tenant", backref="cctv_settings")
    