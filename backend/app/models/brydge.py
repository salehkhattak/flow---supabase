from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, JSON, DateTime
from sqlalchemy.orm import relationship
from app.models.base import Base, TimestampMixin


class Brydge(Base, TimestampMixin):
    """Brydge model for external services"""
    __tablename__ = "brydges"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Type of brydge (github, jira, confluence, slack)
    brydge_type = Column(String, nullable=False, index=True)
    
    # OAuth tokens
    access_token = Column(String, nullable=False)
    refresh_token = Column(String, nullable=True)
    token_expires_at = Column(DateTime, nullable=True)
    
    # Brydge-specific data (renamed from 'config')
    brydge_config = Column(JSON, default={})
    
    # Status
    is_active = Column(Boolean, default=True)
    last_sync_at = Column(DateTime, nullable=True)
    sync_status = Column(String, default="pending")
    sync_progress = Column(Integer, default=0)  # 0-100 percentage
    sync_error = Column(String, nullable=True)
    
    # Relationships
    user = relationship("User", backref="brydges")