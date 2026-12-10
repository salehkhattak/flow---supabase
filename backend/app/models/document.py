from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.models.base import Base, TimestampMixin


class Document(Base, TimestampMixin):
    """Document model for storing metadata about indexed documents"""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    brydge_id = Column(Integer, ForeignKey("brydges.id"), nullable=False)
    
    # Document identifiers
    source_id = Column(String, nullable=False, index=True)  # ID in the source system
    source_url = Column(String, nullable=True)
    
    # Content
    title = Column(String, nullable=True)
    content = Column(Text, nullable=False)
    
    # Vector DB reference
    vector_id = Column(String, nullable=True)  # ID in Weaviate
    
    # Change 'metadata' to 'doc_metadata' to avoid conflict
    doc_metadata = Column(JSONB, default={})
    
    # Relationships
    brydge = relationship("Brydge", backref="documents")