from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import httpx
from app.db.database import get_db
from app.models.brydge import Brydge
from app.models.user import User
from app.config import settings
from app.api.auth import get_current_user
from app.workers.sync_tasks import sync_brydge
import secrets

router = APIRouter()

# Store OAuth state tokens temporarily (in production, use Redis)
oauth_states = {}

@router.get("/github/authorize")
async def github_authorize(current_user: User = Depends(get_current_user)):
    """
    Initiate GitHub OAuth flow for authenticated user
    """
    # Generate a random state token to prevent CSRF
    state = secrets.token_urlsafe(32)
    oauth_states[state] = {
        'user_id': current_user.id,  # Store authenticated user ID
        'expires_at': datetime.utcnow() + timedelta(minutes=10)
    }
    
    # GitHub OAuth URL with prompt=consent to force authorization screen
    github_auth_url = (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={settings.GITHUB_CLIENT_ID}"
        f"&redirect_uri={settings.BACKEND_URL}/api/oauth/github/callback"
        f"&scope=repo,read:user,user:email"
        f"&state={state}"
        f"&prompt=consent"
    )
    
    return {"authorization_url": github_auth_url}


@router.get("/github/callback")
async def github_callback(
    code: str,
    state: str,
    db: Session = Depends(get_db)
):
    """
    Handle GitHub OAuth callback
    """
    # Verify state token
    if state not in oauth_states:
        raise HTTPException(status_code=400, detail="Invalid state token")
    
    oauth_data = oauth_states[state]
    
    # Check if state has expired
    if datetime.utcnow() > oauth_data['expires_at']:
        del oauth_states[state]
        raise HTTPException(status_code=400, detail="State token expired")
    
    user_id = oauth_data['user_id']
    del oauth_states[state]  # Clean up used state
    
    # Verify authenticated user exists
    if user_id is None:
        raise HTTPException(
            status_code=400,
            detail="OAuth state expired or invalid. Please try connecting again."
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found. Please log in again."
        )
    
    # Exchange code for access token
    try:
        async with httpx.AsyncClient() as client:
            token_response = await client.post(
                "https://github.com/login/oauth/access_token",
                data={
                    "client_id": settings.GITHUB_CLIENT_ID,
                    "client_secret": settings.GITHUB_CLIENT_SECRET,
                    "code": code,
                    "redirect_uri": f"{settings.BACKEND_URL}/api/oauth/github/callback"
                },
                headers={"Accept": "application/json"}
            )
            
            token_data = token_response.json()
            
            if "error" in token_data:
                raise HTTPException(
                    status_code=400,
                    detail=f"GitHub OAuth error: {token_data.get('error_description', 'Unknown error')}"
                )
            
            access_token = token_data.get("access_token")
            
            # Get user info from GitHub
            user_response = await client.get(
                "https://api.github.com/user",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/json"
                }
            )
            
            github_user = user_response.json()
            
    except httpx.HTTPError as e:
        raise HTTPException(status_code=500, detail=f"Error communicating with GitHub: {str(e)}")
    
    # Check if brydge already exists
    existing_brydge = db.query(Brydge).filter(
        Brydge.user_id == user_id,
        Brydge.brydge_type == "github"
    ).first()
    
    if existing_brydge:
        # Update existing brydge
        existing_brydge.access_token = access_token
        existing_brydge.is_active = True
        existing_brydge.sync_status = "pending"
        existing_brydge.brydge_config = {
            "github_username": github_user.get("login"),
            "github_user_id": github_user.get("id")
        }
        db.commit()
        brydge_id = existing_brydge.id
    else:
        # Create new brydge
        new_brydge = Brydge(
            user_id=user_id,
            brydge_type="github",
            access_token=access_token,
            is_active=True,
            sync_status="pending",
            brydge_config={
                "github_username": github_user.get("login"),
                "github_user_id": github_user.get("id")
            }
        )
        db.add(new_brydge)
        db.commit()
        db.refresh(new_brydge)
        brydge_id = new_brydge.id
    
    # OAuth Callback - Complete sync implementation
    # 
    # The OAuth callback now includes the complete sync logic from the manual sync.
    # This ensures that when users connect via OAuth, their data is immediately synced.
    # The sync runs in a background thread but with proper error handling and cleanup.
    #
    import threading
    
    def run_oauth_sync():
        """Run complete GitHub data sync with progress updates for OAuth callback"""
        from app.db.database import SessionLocal
        thread_db = None
        try:
            thread_db = SessionLocal()
            # Get the brydge
            thread_brydge = thread_db.query(Brydge).filter(Brydge.id == brydge_id).first()
            if not thread_brydge or not thread_brydge.is_active:
                return
            
            # Update status to syncing
            thread_brydge.sync_status = "syncing"
            thread_brydge.sync_progress = 0
            thread_brydge.sync_error = None
            thread_db.commit()
            
            # Import GitHub brydge handler
            from app.brydges.github import GitHubBrydge
            
            try:
                # Create GitHub handler
                handler = GitHubBrydge(
                    access_token=thread_brydge.access_token,
                    config=thread_brydge.brydge_config
                )
                
                # Fetch data with progress updates
                thread_brydge.sync_progress = 20
                thread_db.commit()
                raw_data = handler.fetch_data()
                
                thread_brydge.sync_progress = 40
                thread_db.commit()
                documents = handler.parse_documents(raw_data)
                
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
                
                # Helper function to create enhanced content for better searchability
                def create_enhanced_content(content: str, title: str = "", url: str = "", metadata: dict = None) -> str:
                    """Create enhanced content combining title, metadata, and content for better searchability"""
                    if metadata is None:
                        metadata = {}
                    
                    # Extract key metadata fields
                    repo_name = metadata.get('repository', {}).get('full_name', '') if isinstance(metadata.get('repository'), dict) else ''
                    author = metadata.get('author', {}).get('login', '') if isinstance(metadata.get('author'), dict) else ''
                    language = metadata.get('language', '')
                    
                    # Clean and sanitize text fields
                    def clean_text(text: str) -> str:
                        if not text:
                            return ''
                        # Remove newlines and extra whitespace, but preserve single spaces
                        return ' '.join(text.replace('\n', ' ').replace('\r', ' ').split())
                    
                    # Build enhanced content with structured format
                    enhanced_parts = []
                    
                    # Add title if available
                    if title:
                        enhanced_parts.append(f"Title: {clean_text(title)}")
                    
                    # Add repository info if available
                    if repo_name:
                        enhanced_parts.append(f"Repository: {clean_text(repo_name)}")
                    
                    # Add author if available
                    if author:
                        enhanced_parts.append(f"Author: {clean_text(author)}")
                    
                    # Add language if available
                    if language:
                        enhanced_parts.append(f"Language: {clean_text(language)}")
                    
                    # Add URL if available
                    if url:
                        enhanced_parts.append(f"URL: {clean_text(url)}")
                    
                    # Add original content
                    if content:
                        enhanced_parts.append(f"Content: {clean_text(content)}")
                    
                    # Join with newlines and limit total length to prevent embedding model issues
                    enhanced_content = '\n'.join(enhanced_parts)
                    
                    # Truncate if too long (embedding models typically have 512 token limits)
                    # Rough estimate: 1 token ≈ 4 characters, so 512 tokens ≈ 2000 characters
                    max_length = 2000
                    if len(enhanced_content) > max_length:
                        # Prioritize keeping the original content, truncate from the end
                        content_part = f"Content: {clean_text(content)}"
                        if len(content_part) > max_length - 200:  # Leave room for metadata
                            content_part = content_part[:max_length - 200] + "..."
                        
                        # Rebuild with truncated content
                        metadata_parts = [part for part in enhanced_parts if not part.startswith("Content:")]
                        enhanced_content = '\n'.join(metadata_parts + [content_part])
                    
                    return enhanced_content
                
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
                        
                        # Create enhanced content for Weaviate (better searchability)
                        enhanced_content = create_enhanced_content(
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
                            source="github",
                            source_id=doc_data["source_id"],
                            url=doc_data.get("url", ""),
                            title=doc_data.get("title", ""),
                            metadata=doc_data.get("metadata", {}),
                            brydge_id=brydge_id
                        ))
                        print(f"Added to vector store: {vector_id}")
                        vector_success_count += 1
                        
                        # Save to database with original content (structured storage)
                        new_doc = Document(
                            brydge_id=brydge_id,
                            source_id=doc_data["source_id"],
                            source_url=doc_data.get("url"),
                            title=doc_data.get("title"),
                            content=doc_data["content"],  # Store original content in database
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
                            new_doc = Document(
                                brydge_id=brydge_id,
                                source_id=doc_data["source_id"],
                                source_url=doc_data.get("url"),
                                title=doc_data.get("title"),
                                content=doc_data["content"],  # Store original content in database
                                vector_id=None,  # No vector ID if vector store failed
                                doc_metadata=doc_data.get("metadata", {})
                            )
                            thread_db.add(new_doc)
                            db_success_count += 1
                            print(f"Saved to database despite vector store error: {doc_data.get('source_id', 'unknown')}")
                        except Exception as db_error:
                            print(f"ERROR saving to database {doc_data.get('source_id', 'unknown')}: {db_error}")
                        continue
                
                # Commit all the documents that were added to the database
                try:
                    thread_db.commit()
                    print(f"Committed {processed_count} documents to database")
                except Exception as commit_error:
                    print(f"Failed to commit documents: {commit_error}")
                    raise commit_error
                
                # Update progress to 80%
                try:
                    thread_brydge.sync_progress = 80
                    thread_db.commit()
                except Exception as progress_error:
                    print(f"Failed to update progress: {progress_error}")
                    raise progress_error
                
                # Mark as completed
                try:
                    thread_brydge.sync_status = "completed"
                    thread_brydge.sync_progress = 100
                    thread_brydge.last_sync_at = datetime.utcnow()
                    thread_brydge.sync_error = None
                    thread_db.commit()
                    print(f"Successfully marked brydge {brydge_id} as completed")
                except Exception as completion_error:
                    print(f"Failed to mark brydge as completed: {completion_error}")
                    raise completion_error
                
                print(f"OAuth GitHub sync completed for brydge {brydge_id}: {processed_count} documents processed")
                print(f"Vector store success: {vector_success_count}/{len(documents)}")
                print(f"Database success: {db_success_count}/{len(documents)}")
                
            except Exception as e:
                # Mark as failed
                thread_brydge.sync_status = "failed"
                thread_brydge.sync_error = str(e)
                thread_db.commit()
                print(f"OAuth GitHub sync failed for brydge {brydge_id}: {e}")
                
        except Exception as e:
            print(f"OAuth sync thread error: {e}")
            # Try to mark the brydge as failed if we have a valid session
            if thread_db:
                try:
                    thread_brydge = thread_db.query(Brydge).filter(Brydge.id == brydge_id).first()
                    if thread_brydge:
                        thread_brydge.sync_status = "failed"
                        thread_brydge.sync_error = str(e)
                        thread_db.commit()
                except Exception as db_error:
                    print(f"Failed to update brydge status: {db_error}")
        finally:
            if thread_db:
                thread_db.close()
    
    # Run the OAuth sync in a background thread
    thread = threading.Thread(target=run_oauth_sync)
    thread.daemon = True
    thread.start()
    
    print(f"GitHub brydge created successfully with ID: {brydge_id}")
    print("OAuth sync started in background thread")
    
    # Redirect to brydges page with success message
    return RedirectResponse(
        url=f"{settings.FRONTEND_URL}/brydges?github_connected=true",
        status_code=302
    )


@router.delete("/github/disconnect")
async def github_disconnect(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Disconnect GitHub brydge
    """
    brydge = db.query(Brydge).filter(
        Brydge.user_id == current_user.id,
        Brydge.brydge_type == "github"
    ).first()
    
    if not brydge:
        raise HTTPException(status_code=404, detail="GitHub brydge not found")
    
    # Delete associated documents from vector store first
    try:
        from app.db.vector_store import get_vector_store
        from app.models.document import Document
        
        # Get all documents associated with this brydge
        documents = db.query(Document).filter(Document.brydge_id == brydge.id).all()
        
        # Delete from vector store using brydge_id (more reliable)
        try:
            get_vector_store().delete_documents_by_brydge_id(brydge.id)
        except Exception as vector_error:
            print(f"Warning: Failed to delete documents from vector store for brydge {brydge.id}: {vector_error}")
            # Fallback: try individual document deletion
            for doc in documents:
                if doc.vector_id:
                    try:
                        get_vector_store().delete_document(doc.vector_id)
                    except Exception as doc_error:
                        print(f"Warning: Failed to delete document {doc.vector_id}: {doc_error}")
        
        # Delete document records from database
        db.query(Document).filter(Document.brydge_id == brydge.id).delete()
        
        print(f"Deleted {len(documents)} documents for GitHub brydge {brydge.id}")
        
    except Exception as e:
        print(f"Warning: Failed to delete documents for GitHub brydge {brydge.id}: {e}")
        # Continue with brydge deletion even if document cleanup fails
    
    # Delete the brydge
    db.delete(brydge)
    db.commit()
    
    return {"message": "GitHub brydge and associated data disconnected successfully"}


@router.get("/status")
async def oauth_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get OAuth connection status for all brydges
    """
    brydges = db.query(Brydge).filter(
        Brydge.user_id == current_user.id
    ).all()
    
    status = {
        "github": None,
        "jira": None,
        "confluence": None,
        "slack": None
    }
    
    for brydge in brydges:
        status[brydge.brydge_type] = {
            "connected": brydge.is_active,
            "last_sync": brydge.last_sync_at,
            "sync_status": brydge.sync_status
        }
    
    return status