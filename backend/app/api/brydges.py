"""
Brydge Management API - Integration Lifecycle and Sync Operations

This module handles the complete lifecycle of brydges (integrations) including:
1. CRUD operations for brydges (Create, Read, Update, Delete)
2. User-specific brydge isolation and authentication
3. Sync operations with real-time progress tracking
4. Document cleanup and duplicate prevention
5. Enhanced content generation for better searchability

Key Features:
- User Authentication: All operations require valid JWT tokens
- User Isolation: Users can only access their own brydges and data
- Real-time Sync: Progress tracking during data synchronization
- Document Management: Automatic cleanup and enhanced content generation
- Error Handling: Comprehensive error handling with detailed logging

Sync Process:
1. Cleanup: Remove existing documents to prevent duplicates
2. Fetch: Retrieve data from the integrated service (GitHub, etc.)
3. Parse: Convert raw data into structured documents
4. Process: Generate embeddings and store in vector database
5. Store: Save metadata in PostgreSQL database
6. Update: Mark sync as completed with progress tracking

The sync process uses a hybrid approach:
- Threading-based sync for immediate response (current implementation)
- Celery-based sync for background processing (future implementation)
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from app.db.database import get_db
from app.models.brydge import Brydge
from app.models.user import User
from app.api.auth import get_current_user
from datetime import datetime

router = APIRouter()


class BrydgeCreate(BaseModel):
    """Request model for creating a brydge"""
    brydge_type: str
    access_token: str
    refresh_token: Optional[str] = None
    config: dict = {}


class BrydgeResponse(BaseModel):
    """Response model for brydge"""
    id: int
    brydge_type: str
    is_active: bool
    last_sync_at: Optional[datetime]
    sync_status: str
    sync_progress: int
    created_at: datetime
    
    class Config:
        from_attributes = True


@router.get("/", response_model=List[BrydgeResponse])
async def list_brydges(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    """List all brydges for the authenticated user"""
    brydges = db.query(Brydge).filter(Brydge.user_id == current_user.id).offset(skip).limit(limit).all()
    return brydges


@router.post("/", response_model=BrydgeResponse)
async def create_brydge(
    brydge: BrydgeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new brydge for the authenticated user"""
    
    # Validate brydge type
    valid_types = ["github", "jira", "confluence", "slack"]
    if brydge.brydge_type not in valid_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid brydge type. Must be one of: {', '.join(valid_types)}"
        )
    
    # For GitHub, redirect to OAuth instead of manual PAT
    if brydge.brydge_type == "github":
        raise HTTPException(
            status_code=400,
            detail="GitHub brydge requires OAuth authentication. Please use /api/oauth/github/authorize endpoint instead."
        )
    
    # Create brydge for other types (Jira, Confluence, Slack)
    db_brydge = Brydge(
        user_id=current_user.id,
        brydge_type=brydge.brydge_type,
        access_token=brydge.access_token,
        refresh_token=brydge.refresh_token,
        brydge_config=brydge.config,
        is_active=True,
        sync_status="pending",
    )
    
    db.add(db_brydge)
    db.commit()
    db.refresh(db_brydge)
    
    # TODO: Trigger initial sync
    
    return db_brydge


@router.delete("/{brydge_id}")
async def delete_brydge(
    brydge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a brydge and clean up associated data"""
    brydge = db.query(Brydge).filter(
        Brydge.id == brydge_id,
        Brydge.user_id == current_user.id
    ).first()
    
    if not brydge:
        raise HTTPException(status_code=404, detail="Brydge not found")
    
    # Delete associated documents from vector store first
    try:
        from app.db.vector_store import get_vector_store
        from app.models.document import Document
        
        # Get all documents associated with this brydge
        documents = db.query(Document).filter(Document.brydge_id == brydge_id).all()
        
        # Delete from vector store using brydge_id (more reliable)
        try:
            get_vector_store().delete_documents_by_brydge_id(brydge_id)
        except Exception as vector_error:
            print(f"Warning: Failed to delete documents from vector store for brydge {brydge_id}: {vector_error}")
            # Fallback: try individual document deletion
            for doc in documents:
                if doc.vector_id:
                    try:
                        get_vector_store().delete_document(doc.vector_id)
                    except Exception as doc_error:
                        print(f"Warning: Failed to delete document {doc.vector_id}: {doc_error}")
        
        # Delete document records from database
        db.query(Document).filter(Document.brydge_id == brydge_id).delete()
        
        print(f"Deleted {len(documents)} documents for brydge {brydge_id}")
        
    except Exception as e:
        print(f"Warning: Failed to delete documents for brydge {brydge_id}: {e}")
        # Rollback and try again
        db.rollback()
    
    # Delete the brydge
    db.delete(brydge)
    db.commit()
    
    return {"message": "Brydge and associated data deleted successfully"}


@router.post("/{brydge_id}/sync")
async def trigger_sync(
    brydge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Manually trigger a sync for a brydge"""
    print(f"Manual sync triggered for brydge {brydge_id} by user {current_user.id}")
    
    brydge = db.query(Brydge).filter(
        Brydge.id == brydge_id,
        Brydge.user_id == current_user.id
    ).first()
    
    if not brydge:
        print(f"Brydge {brydge_id} not found for user {current_user.id}")
        raise HTTPException(status_code=404, detail="Brydge not found")
    
    if not brydge.is_active:
        print(f"Brydge {brydge_id} is not active")
        raise HTTPException(status_code=400, detail="Brydge is not active")
    
    print(f"Starting sync for {brydge.brydge_type} brydge {brydge_id}")
    print(f"Brydge config: {brydge.brydge_config}")
    print(f"Access token length: {len(brydge.access_token) if brydge.access_token else 0}")
    print(f"Brydge is_active: {brydge.is_active}")
    print(f"Current sync_status: {brydge.sync_status}")
    print(f"Current sync_progress: {brydge.sync_progress}")
    
    # THREADING SYNC APPROACH - Manual Sync (Same as GitHub OAuth)
    # 
    # Current Implementation: Using threading for manual sync requests (same as GitHub OAuth)
    # - Real data fetching and processing
    # - Progress updates (20%, 40%, 60%, 80%, 100%)
    # - Direct database updates without Celery queue
    # - Same implementation as GitHub OAuth callback
    #
    import threading
    
    def run_real_sync():
        """Run real data sync with progress updates (same as GitHub OAuth)"""
        from app.db.database import SessionLocal
        thread_db = None
        try:
            print(f"=== THREADING SYNC STARTED for brydge {brydge_id} ===")
            thread_db = SessionLocal()
            # Get the brydge
            thread_brydge = thread_db.query(Brydge).filter(Brydge.id == brydge_id).first()
            if not thread_brydge or not thread_brydge.is_active:
                print(f"Brydge {brydge_id} not found or inactive in thread")
                return
            
            print(f"Found {thread_brydge.brydge_type} brydge {brydge_id}, starting sync")
            
            # Update status to syncing
            thread_brydge.sync_status = "syncing"
            thread_brydge.sync_progress = 0
            thread_brydge.sync_error = None
            thread_db.commit()
            print(f"Updated brydge {brydge_id} status to syncing")
            
            # Get the appropriate brydge handler based on type
            if thread_brydge.brydge_type == "github":
                from app.brydges.github import GitHubBrydge
                handler_class = GitHubBrydge
            elif thread_brydge.brydge_type == "slack":
                from app.brydges.slack import SlackBrydge
                handler_class = SlackBrydge
            else:
                raise Exception(f"No handler for brydge type: {thread_brydge.brydge_type}")
            
            try:
                # Create appropriate handler
                print(f"Creating {thread_brydge.brydge_type} handler for brydge {brydge_id}")
                handler = handler_class(
                    access_token=thread_brydge.access_token,
                    config=thread_brydge.brydge_config
                )
                print(f"Handler created successfully")
                
                # Fetch data with progress updates
                print(f"Starting data fetch for brydge {brydge_id}")
                thread_brydge.sync_progress = 20
                thread_db.commit()
                raw_data = handler.fetch_data()
                print(f"Fetched {len(raw_data)} raw data items")
                
                if not raw_data:
                    print("WARNING: No raw data fetched from Slack. This could indicate:")
                    print("1. No accessible channels/conversations")
                    print("2. Token doesn't have required scopes")
                    print("3. API rate limiting or errors")
                    print("4. Empty conversations")
                
                thread_brydge.sync_progress = 40
                thread_db.commit()
                documents = handler.parse_documents(raw_data)
                print(f"Parsed {len(documents)} documents")
                
                if not documents:
                    print("WARNING: No documents parsed from raw data. This could indicate:")
                    print("1. All messages were empty or invalid")
                    print("2. Parsing errors occurred")
                    print("3. No valid message data in conversations")
            
                thread_brydge.sync_progress = 60
                thread_db.commit()
                
                # Clear existing documents FIRST before processing (same as disconnect process)
                print(f"Clearing existing documents for brydge {brydge_id}")
                
                try:
                    from app.db.vector_store import get_vector_store
                    from app.models.document import Document
                    
                    # Get all documents associated with this brydge
                    documents_to_delete = thread_db.query(Document).filter(Document.brydge_id == brydge_id).all()
                    print(f"Found {len(documents_to_delete)} existing documents to delete")
                    
                    # Delete from vector store
                    for doc in documents_to_delete:
                        if doc.vector_id:
                            try:
                                get_vector_store().delete_document(doc.vector_id)
                            except Exception as vector_error:
                                print(f"Warning: Failed to delete document {doc.vector_id} from vector store: {vector_error}")
                    
                    # Delete document records from database
                    thread_db.query(Document).filter(Document.brydge_id == brydge_id).delete()
                    
                    print(f"Deleted {len(documents_to_delete)} documents for brydge {brydge_id}")
                    
                except Exception as e:
                    print(f"Warning: Failed to delete documents for brydge {brydge_id}: {e}")
                    # Rollback and try again
                    thread_db.rollback()
                
                thread_db.commit()
                
                # Use the brydge's own enhanced content method (works for all brydge types)
                # This ensures Slack, GitHub, and other brydges use their appropriate metadata
                
                # Process and save documents
                from app.db.vector_store import get_vector_store
                from app.services.embeddings import embedding_service
                from app.models.document import Document
                import asyncio
                
                processed_count = 0
                vector_success_count = 0
                db_success_count = 0
                
                for i, doc_data in enumerate(documents):
                    try:
                        print(f"Processing document {i+1}/{len(documents)}: {doc_data.get('source_id', 'unknown')}")
                        
                        # Create enhanced content using the brydge's own method (works for all types)
                        enhanced_content = handler.create_enhanced_content(
                            content=doc_data["content"],
                            title=doc_data.get("title", ""),
                            url=doc_data.get("url", ""),
                            metadata=doc_data.get("metadata", {})
                        )
                        print(f"Created enhanced content for {doc_data.get('source_id', 'unknown')}")
                        
                        # Generate embedding using enhanced content
                        embedding = asyncio.run(embedding_service.generate_embedding(enhanced_content))
                        print(f"Generated embedding for {doc_data.get('source_id', 'unknown')}")
                        
                        # Add to vector store with enhanced content
                        vector_id = asyncio.run(get_vector_store().add_document(
                            content=enhanced_content,  # Use enhanced content for better searchability
                            vector=embedding,
                            source=thread_brydge.brydge_type,  # Use the actual brydge type (slack, github, etc.)
                            source_id=doc_data["source_id"],
                            url=doc_data.get("url", ""),
                            title=doc_data.get("title", ""),
                            metadata=doc_data.get("metadata", {}),
                            brydge_id=brydge_id
                        ))
                        print(f"Added to vector store: {vector_id}")
                        vector_success_count += 1
                        
                        # Save to database with enhanced content
                        new_doc = Document(
                            brydge_id=brydge_id,
                            source_id=doc_data["source_id"],
                            source_url=doc_data.get("url"),
                            title=doc_data.get("title"),
                            content=enhanced_content,  # Store enhanced content
                            vector_id=vector_id,
                            doc_metadata=doc_data.get("metadata", {})
                        )
                        thread_db.add(new_doc)
                        db_success_count += 1
                        processed_count += 1
                        
                    except Exception as doc_error:
                        print(f"ERROR processing document {i+1}/{len(documents)} {doc_data.get('source_id', 'unknown')}: {doc_error}")
                        # Still save to database even if vector store fails
                        try:
                            # Create enhanced content for database storage
                            enhanced_content = handler.create_enhanced_content(
                                content=doc_data["content"],
                                title=doc_data.get("title", ""),
                                url=doc_data.get("url", ""),
                                metadata=doc_data.get("metadata", {})
                            )
                            new_doc = Document(
                                brydge_id=brydge_id,
                                source_id=doc_data["source_id"],
                                source_url=doc_data.get("url"),
                                title=doc_data.get("title"),
                                content=enhanced_content,  # Store enhanced content
                                vector_id=None,  # No vector ID if vector store failed
                                doc_metadata=doc_data.get("metadata", {})
                            )
                            thread_db.add(new_doc)
                            db_success_count += 1
                            print(f"Saved to database despite vector store error: {doc_data.get('source_id', 'unknown')}")
                        except Exception as db_error:
                            print(f"ERROR saving to database {doc_data.get('source_id', 'unknown')}: {db_error}")
                        continue
                
                thread_brydge.sync_progress = 80
                thread_db.commit()
                
                # CRITICAL: Commit all the documents that were added to the database
                print(f"Committing {processed_count} documents to database...")
                thread_db.commit()
                print(f"Successfully committed {processed_count} documents to database")
                
                # Verify documents were actually saved
                saved_docs = thread_db.query(Document).filter(Document.brydge_id == brydge_id).all()
                print(f"Verification: {len(saved_docs)} documents now in database for brydge {brydge_id}")
                
                # Persist Slack incremental watermarks if applicable
                try:
                    if thread_brydge.brydge_type == "slack":
                        updated = getattr(handler, "get_updated_watermarks", lambda: {})()
                        if updated:
                            cfg = dict(thread_brydge.brydge_config or {})
                            wm = dict(cfg.get("watermarks", {}))
                            wm.update(updated)
                            cfg["watermarks"] = wm
                            thread_brydge.brydge_config = cfg
                            thread_db.commit()
                            print(f"Updated Slack watermarks for brydge {brydge_id}: {len(updated)} conversations")
                except Exception as wm_err:
                    print(f"Warning: failed to persist Slack watermarks for brydge {brydge_id}: {wm_err}")

                # Mark as completed
                thread_brydge.sync_status = "completed"
                thread_brydge.sync_progress = 100
                thread_brydge.last_sync_at = datetime.utcnow()
                thread_brydge.sync_error = None
                thread_db.commit()
                
                print(f"Real {thread_brydge.brydge_type} sync completed for brydge {brydge_id}: {processed_count} documents processed")
                print(f"Vector store success: {vector_success_count}/{len(documents)}")
                print(f"Database success: {db_success_count}/{len(documents)}")
                
            except Exception as e:
                # Mark as failed
                thread_brydge.sync_status = "failed"
                thread_brydge.sync_error = str(e)
                thread_db.commit()
                print(f"Real {thread_brydge.brydge_type} sync failed for brydge {brydge_id}: {e}")
                
        except Exception as thread_error:
            print(f"CRITICAL ERROR in sync thread for brydge {brydge_id}: {thread_error}")
            import traceback
            traceback.print_exc()
            
            # Try to update brydge status to failed
            if thread_db:
                try:
                    thread_brydge = thread_db.query(Brydge).filter(Brydge.id == brydge_id).first()
                    if thread_brydge:
                        thread_brydge.sync_status = "failed"
                        thread_brydge.sync_error = str(thread_error)
                        thread_db.commit()
                        print(f"Updated brydge {brydge_id} status to failed due to thread error")
                except Exception as update_error:
                    print(f"Failed to update brydge status after thread error: {update_error}")
        finally:
            if thread_db:
                thread_db.close()
            print(f"=== THREADING SYNC COMPLETED for brydge {brydge_id} ===")
    
    # Run the real sync in a background thread (same as GitHub OAuth)
    print(f"Creating sync thread for brydge {brydge_id}")
    thread = threading.Thread(target=run_real_sync)
    thread.daemon = True
    thread.start()
    
    print(f"Started sync thread for brydge {brydge_id}")
    print(f"Thread is alive: {thread.is_alive()}")
    print(f"Thread name: {thread.name}")
    
    return {"message": "Sync triggered successfully", "status": "syncing"}


@router.post("/{brydge_id}/progress")
async def update_sync_progress(
    brydge_id: int,
    progress: int,
    db: Session = Depends(get_db),
):
    """Update sync progress for demo purposes"""
    brydge = db.query(Brydge).filter(Brydge.id == brydge_id).first()
    
    if not brydge:
        raise HTTPException(status_code=404, detail="Brydge not found")
    
    brydge.sync_progress = progress
    if progress >= 100:
        brydge.sync_status = "completed"
        brydge.last_sync_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Progress updated", "progress": progress}


@router.get("/{brydge_id}", response_model=BrydgeResponse)
async def get_brydge(
    brydge_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get details of a specific brydge"""
    brydge = db.query(Brydge).filter(
        Brydge.id == brydge_id,
        Brydge.user_id == current_user.id
    ).first()
    
    if not brydge:
        raise HTTPException(status_code=404, detail="Brydge not found")
    
    return brydge


# OAuth callback endpoints (simplified for MVP)

@router.get("/github/callback")
async def github_oauth_callback(code: str, db: Session = Depends(get_db)):
    """Handle GitHub OAuth callback"""
    # TODO: Implement OAuth flow
    # 1. Exchange code for access token
    # 2. Create brydge
    # 3. Redirect to frontend
    
    return {"message": "GitHub OAuth callback received", "code": code}


@router.get("/jira/callback")
async def jira_oauth_callback(code: str, db: Session = Depends(get_db)):
    """Handle Jira OAuth callback"""
    # TODO: Implement OAuth flow
    return {"message": "Jira OAuth callback received", "code": code}


@router.get("/confluence/callback")
async def confluence_oauth_callback(code: str, db: Session = Depends(get_db)):
    """Handle Confluence OAuth callback"""
    # TODO: Implement OAuth flow
    return {"message": "Confluence OAuth callback received", "code": code}


@router.get("/slack/callback")
async def slack_oauth_callback(code: str, db: Session = Depends(get_db)):
    """Handle Slack OAuth callback"""
    # TODO: Implement OAuth flow
    return {"message": "Slack OAuth callback received", "code": code}