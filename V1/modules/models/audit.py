from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, BigInteger, Text, Float, ARRAY, TIMESTAMP, text
from sqlalchemy.orm import relationship
from sqlalchemy.types import TIMESTAMP
from V1.utils.db import Base
from datetime import datetime
from datetime import timezone
from sqlalchemy.dialects.postgresql import JSONB

############################### Audit Trail ###############################

class AuditEvent(Base):
    __tablename__ = 'AuditEvents'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    request_id = Column(String, nullable=True)
    occurred_at = Column(TIMESTAMP(timezone=True), default=datetime.now(timezone.utc), nullable=False)

    # Actor
    tenant_id = Column(Integer, ForeignKey('tenants.id', ondelete="SET NULL"), nullable=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete="SET NULL"), nullable=True)
    username = Column(String, nullable=True)
    role_id = Column(Integer, ForeignKey('roles.id', ondelete="SET NULL"), nullable=True)

    # Request/Response
    method = Column(String, nullable=True)
    path = Column(String, nullable=True)
    query = Column(Text, nullable=True)
    status_code = Column(Integer, nullable=True)
    duration_ms = Column(Float, nullable=True)
    ip = Column(String, nullable=True)
    user_agent = Column(Text, nullable=True)
    request_body = Column(JSONB, nullable=True)
    response_body = Column(JSONB, nullable=True)

    # Classification
    module_id = Column(Integer, nullable=True)
    endpoint_name = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    is_user_activity = Column(Boolean, nullable=False, default=False,server_default=text("false"))

    # Relationships (optional backrefs)
    tenant = relationship("Tenant", foreign_keys=[tenant_id])
    user = relationship("User", foreign_keys=[user_id])
    role = relationship("Role", foreign_keys=[role_id])


class DataChange(Base):
    __tablename__ = 'DataChanges'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    request_id = Column(String, nullable=True)
    occurred_at = Column(TIMESTAMP(timezone=True), default=datetime.now(timezone.utc), nullable=False)

    # Actor
    tenant_id = Column(Integer, ForeignKey('tenants.id', ondelete="SET NULL"), nullable=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete="SET NULL"), nullable=True)
    username = Column(String, nullable=True)

    # What changed
    entity_name = Column(String, nullable=False)  # e.g., 'Device'
    entity_pk = Column(String, nullable=False)    # store PK as string for flexibility
    operation = Column(String, nullable=False)    # CREATE/UPDATE/DELETE
    before_json = Column(JSONB, nullable=True)
    after_json = Column(JSONB, nullable=True)
    changed_keys = Column(ARRAY(String), nullable=True)

    # Additional context
    reason = Column(String, nullable=True)
    module_id = Column(Integer, nullable=True)
    audit_event_id = Column(BigInteger, ForeignKey('AuditEvents.id', ondelete="SET NULL"), nullable=True)

    # Relationships
    tenant = relationship("Tenant", foreign_keys=[tenant_id])
    user = relationship("User", foreign_keys=[user_id])
    audit_event = relationship("AuditEvent", foreign_keys=[audit_event_id])