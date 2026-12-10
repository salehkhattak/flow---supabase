from sqlalchemy import Column, String, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import uuid
from app.models.base import Base, TimestampMixin


class AgentStep(Base, TimestampMixin):
    __tablename__ = "agent_steps"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    execution_id = Column(String, ForeignKey('agent_executions.id', ondelete='CASCADE'), nullable=False, index=True)
    agent_name = Column(String(100), nullable=False, index=True)
    step_type = Column(String(50), nullable=False, index=True)
    content = Column(JSONB, nullable=False)
    status = Column(String(50), nullable=False, default="in_progress")

    # Relationships
    execution = relationship("AgentExecution", back_populates="steps")
    approval_gate = relationship("ApprovalGate", back_populates="step", uselist=False)

    # Composite indexes for common query patterns
    __table_args__ = (
        Index('ix_agent_steps_execution_created', 'execution_id', 'created_at'),
        Index('ix_agent_steps_execution_status', 'execution_id', 'status'),
    )
