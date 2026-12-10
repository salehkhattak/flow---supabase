"""
Base OAuth Provider and Router - Extensible OAuth Framework

This module provides a base OAuth implementation that can be extended for different
providers (GitHub, Jira, Confluence, Slack, etc.). It handles the complete OAuth 2.0 flow:

1. Authorization: Generate authorization URLs with secure state tokens
2. Callback: Exchange authorization codes for access tokens
3. User Info: Fetch user information from the provider
4. Brydge Management: Create/update brydge records in the database
5. Token Storage: Securely store access tokens for API calls

Key Features:
- Secure state management to prevent CSRF attacks
- Automatic token refresh handling
- User-specific brydge isolation
- Extensible provider system
- Comprehensive error handling

The BaseOAuthProvider class defines the interface that all OAuth providers must implement.
The create_oauth_router function creates a FastAPI router with all necessary endpoints.
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, Callable
from datetime import datetime
from app.db.database import get_db
from app.models.user import User
from app.models.brydge import Brydge
from app.api.auth import get_current_user
from app.utils.oauth_utils import oauth_state_manager, token_exchanger, brydge_manager
from app.config import settings


class BaseOAuthProvider:
    """Base class for OAuth providers"""
    
    def __init__(self, provider_name: str):
        self.provider_name = provider_name
    
    def get_client_id(self) -> str:
        """Get OAuth client ID from settings"""
        client_id_attr = f"{self.provider_name.upper()}_CLIENT_ID"
        return getattr(settings, client_id_attr, "")
    
    def get_client_secret(self) -> str:
        """Get OAuth client secret from settings"""
        client_secret_attr = f"{self.provider_name.upper()}_CLIENT_SECRET"
        return getattr(settings, client_secret_attr, "")
    
    def get_authorize_url(self, state: str) -> str:
        """Get OAuth authorization URL - must be implemented by subclasses"""
        raise NotImplementedError
    
    def get_token_url(self) -> str:
        """Get OAuth token exchange URL - must be implemented by subclasses"""
        raise NotImplementedError
    
    def get_user_info_url(self) -> str:
        """Get user info URL - must be implemented by subclasses"""
        raise NotImplementedError
    
    def get_scopes(self) -> list:
        """Get OAuth scopes - must be implemented by subclasses"""
        raise NotImplementedError
    
    def parse_user_info(self, user_info: Dict[str, Any]) -> Dict[str, Any]:
        """Parse user info into standard format - must be implemented by subclasses"""
        raise NotImplementedError
    
    def get_extra_token_params(self) -> Dict[str, Any]:
        """Get extra parameters for token exchange - override if needed"""
        return {}

    def get_user_scopes(self) -> list:
        """Optional: user token scopes for providers supporting user access tokens"""
        return []

    def select_access_token(self, token_response: Dict[str, Any]) -> str | None:
        """Select which access token to use from token response; default 'access_token'"""
        return token_response.get("access_token")


def create_oauth_router(provider: BaseOAuthProvider) -> APIRouter:
    """
    Create an OAuth router for a specific provider
    
    Args:
        provider: OAuth provider implementation
    
    Returns:
        FastAPI router with OAuth endpoints
    """
    router = APIRouter()
    
    @router.get(f"/{provider.provider_name}/authorize")
    async def authorize(current_user: User = Depends(get_current_user)):
        """
        Initiate OAuth flow for the provider
        """
        # Generate OAuth state
        state = oauth_state_manager.generate_state(current_user.id, provider.provider_name)
        
        # Get authorization URL
        auth_url = provider.get_authorize_url(state)
        
        return {"authorization_url": auth_url}
    
    @router.get(f"/{provider.provider_name}/callback")
    async def callback(
        code: str,
        state: str,
        db: Session = Depends(get_db)
    ):
        """
        Handle OAuth callback
        """
        # Validate state
        state_data = oauth_state_manager.validate_state(state)
        if not state_data:
            raise HTTPException(
                status_code=400,
                detail="OAuth state expired or invalid. Please try connecting again."
            )
        
        user_id = state_data['user_id']
        oauth_state_manager.cleanup_state(state)
        
        # Verify user exists
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=404,
                detail="User not found. Please log in again."
            )
        
        try:
            # Exchange code for token
            token_response = await token_exchanger.exchange_code_for_token(
                provider=provider.provider_name,
                code=code,
                client_id=provider.get_client_id(),
                client_secret=provider.get_client_secret(),
                redirect_uri=f"{settings.BACKEND_URL}/api/oauth/{provider.provider_name}/callback",
                token_url=provider.get_token_url(),
                **provider.get_extra_token_params()
            )
            # Surface provider-specific error details if any (e.g., Slack returns { ok: false, error: "..." })
            if isinstance(token_response, dict):
                provider_error = token_response.get("error")
                ok_flag = token_response.get("ok")
                if provider_error or (ok_flag is False):
                    raise HTTPException(
                        status_code=400,
                        detail=f"OAuth provider error: {provider_error or 'unknown_error'}"
                    )

            # Allow provider to decide which token to use (e.g., Slack user token)
            access_token = provider.select_access_token(token_response)
            if not access_token:
                raise HTTPException(
                    status_code=400,
                    detail="Failed to obtain access token from OAuth provider"
                )
            
            # Get user info
            user_info_response = await token_exchanger.get_user_info(
                provider=provider.provider_name,
                access_token=access_token,
                user_info_url=provider.get_user_info_url()
            )
            
            # Parse user info
            user_info = provider.parse_user_info(user_info_response)
            
            # Create or update brydge
            brydge = brydge_manager.create_or_update_brydge(
                db=db,
                user=user,
                provider=provider.provider_name,
                access_token=access_token,
                user_info=user_info,
                refresh_token=token_response.get("refresh_token"),
                config=user_info
            )
            
            # Trigger immediate sync for all providers after OAuth completion (same as GitHub)
            import threading
            
            def run_oauth_sync():
                """Run complete data sync with progress updates for OAuth callback"""
                from app.db.database import SessionLocal
                thread_db = None
                try:
                    thread_db = SessionLocal()
                    # Get the brydge
                    thread_brydge = thread_db.query(Brydge).filter(Brydge.id == brydge.id).first()
                    if not thread_brydge or not thread_brydge.is_active:
                        return
                    
                    # Update status to syncing
                    thread_brydge.sync_status = "syncing"
                    thread_brydge.sync_progress = 0
                    thread_brydge.sync_error = None
                    thread_db.commit()
                    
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
                        handler = handler_class(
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
                        
                        # Clear existing documents FIRST before processing
                        print(f"Clearing existing documents for brydge {brydge.id}")
                        
                        try:
                            from app.db.vector_store import get_vector_store
                            from app.models.document import Document
                            
                            # Get all documents associated with this brydge
                            documents_to_delete = thread_db.query(Document).filter(Document.brydge_id == brydge.id).all()
                            print(f"Found {len(documents_to_delete)} existing documents to delete")
                            
                            # Delete from vector store
                            for doc in documents_to_delete:
                                if doc.vector_id:
                                    try:
                                        get_vector_store().delete_document(doc.vector_id)
                                    except Exception as vector_error:
                                        print(f"Warning: Failed to delete document {doc.vector_id} from vector store: {vector_error}")
                            
                            # Delete document records from database
                            thread_db.query(Document).filter(Document.brydge_id == brydge.id).delete()
                            
                            print(f"Deleted {len(documents_to_delete)} documents for brydge {brydge.id}")
                            
                        except Exception as e:
                            print(f"Warning: Failed to delete documents for brydge {brydge.id}: {e}")
                            thread_db.rollback()
                        
                        thread_db.commit()
                        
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
                                
                                # Create enhanced content using the brydge's own method
                                enhanced_content = handler.create_enhanced_content(
                                    content=doc_data["content"],
                                    title=doc_data.get("title", ""),
                                    url=doc_data.get("url", ""),
                                    metadata=doc_data.get("metadata", {})
                                )
                                
                                # Generate embedding using enhanced content
                                embedding = asyncio.run(embedding_service.generate_embedding(enhanced_content))
                                
                                # Add to vector store with enhanced content
                                vector_id = asyncio.run(get_vector_store().add_document(
                                    content=enhanced_content,
                                    vector=embedding,
                                    source=thread_brydge.brydge_type,
                                    source_id=doc_data["source_id"],
                                    url=doc_data.get("url", ""),
                                    title=doc_data.get("title", ""),
                                    metadata=doc_data.get("metadata", {}),
                                    brydge_id=brydge.id
                                ))
                                vector_success_count += 1
                                
                                # Save to database with enhanced content
                                new_doc = Document(
                                    brydge_id=brydge.id,
                                    source_id=doc_data["source_id"],
                                    source_url=doc_data.get("url"),
                                    title=doc_data.get("title"),
                                    content=enhanced_content,
                                    vector_id=vector_id,
                                    doc_metadata=doc_data.get("metadata", {})
                                )
                                thread_db.add(new_doc)
                                db_success_count += 1
                                processed_count += 1
                                
                            except Exception as doc_error:
                                print(f"ERROR processing document {i+1}/{len(documents)} {doc_data.get('source_id', 'unknown')}: {doc_error}")
                                continue
                        
                        # Commit all the documents that were added to the database
                        thread_db.commit()
                        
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
                                    print(f"Updated Slack watermarks for brydge {brydge.id}: {len(updated)} conversations")
                        except Exception as wm_err:
                            print(f"Warning: failed to persist Slack watermarks for brydge {brydge.id}: {wm_err}")

                        # Mark as completed
                        thread_brydge.sync_status = "completed"
                        thread_brydge.sync_progress = 100
                        thread_brydge.last_sync_at = datetime.utcnow()
                        thread_brydge.sync_error = None
                        thread_db.commit()
                        
                        print(f"OAuth {thread_brydge.brydge_type} sync completed for brydge {brydge.id}: {processed_count} documents processed")
                        print(f"Vector store success: {vector_success_count}/{len(documents)}")
                        print(f"Database success: {db_success_count}/{len(documents)}")
                        
                    except Exception as e:
                        # Mark as failed
                        thread_brydge.sync_status = "failed"
                        thread_brydge.sync_error = str(e)
                        thread_db.commit()
                        print(f"OAuth {thread_brydge.brydge_type} sync failed for brydge {brydge.id}: {e}")
                        
                except Exception as e:
                    print(f"OAuth sync thread error: {e}")
                    if thread_db:
                        try:
                            thread_brydge = thread_db.query(Brydge).filter(Brydge.id == brydge.id).first()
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
            
            print(f"{provider.provider_name} brydge created successfully with ID: {brydge.id}")
            print("OAuth sync started in background thread")
            
            # Redirect to frontend with success
            return RedirectResponse(
                url=f"{settings.FRONTEND_URL}/brydges?{provider.provider_name}_connected=true"
            )
            
        except Exception as e:
            print(f"OAuth callback error for {provider.provider_name}: {e}")
            raise HTTPException(
                status_code=400,
                detail=f"Failed to complete OAuth flow: {str(e)}"
            )
    
    @router.delete(f"/{provider.provider_name}/disconnect")
    async def disconnect(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ):
        """
        Disconnect the OAuth provider
        """
        # Find the brydge
        brydge = db.query(Brydge).filter(
            Brydge.user_id == current_user.id,
            Brydge.brydge_type == provider.provider_name
        ).first()
        
        if not brydge:
            raise HTTPException(
                status_code=404,
                detail=f"{provider.provider_name} integration not found"
            )
        
        try:
            # Clean up brydge data
            brydge_manager.cleanup_brydge_data(db, brydge.id)
            
            # Delete the brydge
            db.delete(brydge)
            db.commit()
            
            return {"message": f"{provider.provider_name} integration disconnected successfully"}
            
        except Exception as e:
            print(f"Error disconnecting {provider.provider_name}: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to disconnect {provider.provider_name} integration"
            )
    
    return router
