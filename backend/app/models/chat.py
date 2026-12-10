from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import relationship
from app.models.base import Base, TimestampMixin


class ChatSession(Base, TimestampMixin):
    """Chat session model for storing conversation threads"""
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Session metadata
    title = Column(String, nullable=True)  # Auto-generated or user-set title
    is_active = Column(Boolean, default=True)
    
    # Relationships
    user = relationship("User", backref="chat_sessions")
    messages = relationship("ChatMessage", back_populates="chat_session", cascade="all, delete-orphan")


class ChatMessage(Base, TimestampMixin):
    """Chat message model for storing individual messages in conversations"""
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    chat_session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)
    
    # Message content
    role = Column(String, nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    
    # Optional metadata
    sources = Column(Text, nullable=True)  # JSON string of sources
    error = Column(Boolean, default=False)
    
    # Relationships
    chat_session = relationship("ChatSession", back_populates="messages")
