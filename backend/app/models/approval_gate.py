from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import uuid
from app.models.base import Base, TimestampMixin


class ApprovalGate(Base, TimestampMixin):
    __tablename__ = "approval_gates"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    step_id = Column(String, ForeignKey('agent_steps.id', ondelete='CASCADE'), nullable=False, index=True)
    gate_type = Column(String(50), nullable=False, index=True)
    preview_data = Column(JSONB, nullable=False)
    status = Column(String(50), nullable=False, default="pending", index=True)
    approved_at = Column(DateTime, nullable=True)
    approved_by = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)

    # Relationships
    step = relationship("AgentStep", back_populates="approval_gate")
    approver = relationship("User")

    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint('step_id', name='uq_approval_gates_step_id'),
        Index('ix_approval_gates_status_created', 'status', 'created_at'),
    )
