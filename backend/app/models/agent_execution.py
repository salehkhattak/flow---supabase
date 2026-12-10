from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import text
import uuid
from app.models.base import Base, TimestampMixin


class AgentExecution(Base, TimestampMixin):
    __tablename__ = "agent_executions"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey('users.id', ondelete='RESTRICT'), nullable=False, index=True)
    trigger_source = Column(String(50), nullable=False, index=True)
    trigger_data = Column(JSONB, default=dict, server_default=text("'{}'::jsonb"))
    status = Column(String(50), nullable=False, index=True, default="planning")
    execution_plan = Column(JSONB, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", backref="agent_executions")
    steps = relationship("AgentStep", back_populates="execution", cascade="all, delete-orphan")
