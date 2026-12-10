"""
Chat API - Conversation Management and Context Preservation

This module handles:
1. Chat session creation and management
2. Message storage and retrieval
3. Context-aware conversation processing
4. Thread-based chat functionality
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import json

from app.db.database import get_db
from app.models.chat import ChatSession, ChatMessage
from app.models.user import User
from app.api.auth import get_current_user
from app.services.llm import llm_service
from app.services.embeddings import embedding_service
from app.db.vector_store import get_vector_store
from app.models.brydge import Brydge
from app.models.document import Document

router = APIRouter()


class ChatMessageRequest(BaseModel):
    """Request model for sending a chat message"""
    content: str
    chat_session_id: Optional[int] = None


class ChatMessageResponse(BaseModel):
    """Response model for chat messages"""
    id: int
    role: str
    content: str
    sources: Optional[List[dict]] = None
    error: bool = False
    created_at: datetime
    chat_session_id: int  # Add session ID to response
    
    class Config:
        from_attributes = True


class ChatSessionResponse(BaseModel):
    """Response model for chat sessions"""
    id: int
    title: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    message_count: int
    
    class Config:
        from_attributes = True


# Chat sessions are created automatically when first message is sent


@router.get("/sessions", response_model=List[ChatSessionResponse])
async def list_chat_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
):
    """List chat sessions for the current user"""
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id,
        ChatSession.is_active == True
    ).order_by(ChatSession.updated_at.desc()).offset(skip).limit(limit).all()
    
    # Add message count to each session
    for session in sessions:
        session.message_count = db.query(ChatMessage).filter(
            ChatMessage.chat_session_id == session.id
        ).count()
    
    return sessions


@router.get("/sessions/{session_id}", response_model=ChatSessionResponse)
async def get_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a specific chat session"""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    # Add message count
    session.message_count = db.query(ChatMessage).filter(
        ChatMessage.chat_session_id == session.id
    ).count()
    
    return session


@router.get("/sessions/{session_id}/messages", response_model=List[ChatMessageResponse])
async def get_chat_messages(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """Get messages for a specific chat session"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    messages = db.query(ChatMessage).filter(
        ChatMessage.chat_session_id == session_id
    ).order_by(ChatMessage.created_at.asc()).offset(skip).limit(limit).all()
    
    # Parse sources JSON for each message
    for message in messages:
        if message.sources:
            try:
                message.sources = json.loads(message.sources)
            except json.JSONDecodeError:
                message.sources = []
        else:
            message.sources = []
    
    return messages


@router.post("/sessions/{session_id}/messages", response_model=ChatMessageResponse)
async def send_message(
    session_id: int,
    message_data: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send a message in a chat session"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    # Store user message
    user_message = ChatMessage(
        chat_session_id=session_id,
        role="user",
        content=message_data.content
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    
    try:
        # Get conversation history for context (excluding the current user message)
        conversation_history = db.query(ChatMessage).filter(
            ChatMessage.chat_session_id == session_id,
            ChatMessage.id != user_message.id  # Exclude the current user message
        ).order_by(ChatMessage.created_at.asc()).all()
        
        # Get active brydges for the current user
        active_brydges = db.query(Brydge).filter(
            Brydge.user_id == current_user.id, 
            Brydge.is_active == True
        ).all()
        active_brydge_ids = [b.id for b in active_brydges]
        
        # Generate query embedding
        query_embedding = await embedding_service.generate_embedding(message_data.content)
        
        # Search vector database for relevant documents
        results = []
        for brydge_id in active_brydge_ids:
            brydge_results = await get_vector_store().hybrid_search(
                query_text=message_data.content,
                query_vector=query_embedding,
                limit=10,
                brydge_id_filter=brydge_id,
            )
            results.extend(brydge_results)
        
        # Deduplicate results
        if results:
            unique_results = {}
            for doc in results:
                doc_id = None
                if '_additional' in doc and 'id' in doc['_additional']:
                    doc_id = doc['_additional']['id']
                elif 'id' in doc:
                    doc_id = doc['id']
                elif 'url' in doc:
                    doc_id = doc['url']
                else:
                    doc_id = str(doc)
                
                if doc_id not in unique_results:
                    unique_results[doc_id] = doc
            
            results = list(unique_results.values())
        
        # Build conversation context for LLM
        conversation_context = _build_conversation_context(conversation_history)
        
        # Generate answer using LLM with conversation context
        if results:
            answer = await llm_service.generate_answer_with_context(
                query=message_data.content,
                context_documents=results,
                conversation_history=conversation_context
            )
        else:
            answer = await llm_service.generate_answer_with_context(
                query=message_data.content,
                conversation_history=conversation_context
            )
        
        # Store assistant message
        assistant_message = ChatMessage(
            chat_session_id=session_id,
            role="assistant",
            content=answer,
            sources=json.dumps(results) if results else None
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        
        # Update session timestamp
        session.updated_at = datetime.utcnow()
        db.commit()
        
        # Parse sources for response
        if assistant_message.sources:
            try:
                assistant_message.sources = json.loads(assistant_message.sources)
            except json.JSONDecodeError:
                assistant_message.sources = []
        else:
            assistant_message.sources = []
        
        # Add session ID to response
        assistant_message.chat_session_id = session_id
        
        return assistant_message
        
    except Exception as e:
        # Store error message
        error_message = ChatMessage(
            chat_session_id=session_id,
            role="assistant",
            content=f"Sorry, I encountered an error: {str(e)}",
            error=True
        )
        db.add(error_message)
        db.commit()
        db.refresh(error_message)
        
        # Add session ID to error response
        error_message.chat_session_id = session_id
        
        return error_message


@router.post("/messages", response_model=ChatMessageResponse)
async def send_message_new_session(
    message_data: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send a message, creating a new session if none specified"""
    # Create new session if none provided
    if not message_data.chat_session_id:
        # Generate a title from the first message (truncated to 45 chars at word boundary)
        content = message_data.content.strip()
        if len(content) <= 45:
            title = content
        else:
            # Find the last word that ends within 42 characters
            truncated = content[:42]
            last_space = truncated.rfind(' ')
            if last_space > 0:
                title = content[:last_space] + "..."
            else:
                title = content[:42] + "..."
        session = ChatSession(
            user_id=current_user.id,
            title=title,
            is_active=True
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        session_id = session.id
    else:
        session_id = message_data.chat_session_id
    
    # Use the existing send_message endpoint
    return await send_message(session_id, message_data, current_user, db)


@router.put("/sessions/{session_id}", response_model=ChatSessionResponse)
async def update_chat_session(
    session_id: int,
    title: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a chat session title"""
    # Validate and truncate title to 45 characters
    if len(title) > 45:
        title = title[:45]
    
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    session.title = title
    session.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(session)
    
    # Add message count
    session.message_count = db.query(ChatMessage).filter(
        ChatMessage.chat_session_id == session_id
    ).count()
    
    return session


@router.delete("/sessions/{session_id}")
async def delete_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a chat session"""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    
    # Mark as inactive instead of deleting
    session.is_active = False
    db.commit()
    
    return {"message": "Chat session deleted successfully"}


def _build_conversation_context(conversation_history: List[ChatMessage]) -> str:
    """Build conversation context string from message history"""
    if not conversation_history:
        return ""
    
    # Only include recent conversation history (last 10 messages) to avoid token limits
    recent_messages = conversation_history[-10:]
    
    context_parts = []
    for message in recent_messages:
        role = "User" if message.role == "user" else "Assistant"
        context_parts.append(f"{role}: {message.content}")
    
    return "\n".join(context_parts)
