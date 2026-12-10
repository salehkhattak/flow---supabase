"""
OAuth Utilities - Core OAuth Implementation Components

This module provides the core utilities for implementing OAuth 2.0 flows across
different providers (GitHub, Jira, Confluence, Slack, etc.). It includes:

1. OAuthStateManager: Secure state token generation and validation for CSRF protection
2. OAuthTokenExchanger: Handles authorization code to access token exchange
3. BrydgeManager: Manages brydge lifecycle (create, update, delete) with user isolation
4. ContentEnhancer: Enhances document content with metadata for better searchability

These utilities are designed to be provider-agnostic and can be used by any
OAuth provider implementation. They handle security, token management, and
database operations in a standardized way.

Security Features:
- CSRF protection via secure state tokens
- Token expiration handling
- User-specific data isolation
- Secure token storage
"""
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import httpx
import secrets
from sqlalchemy.orm import Session
from app.models.brydge import Brydge
from app.models.user import User


class OAuthStateManager:
    """Manages OAuth state tokens for security"""
    
    def __init__(self):
        self.oauth_states = {}  # Fallback in-memory storage
        self._redis_client = None
    
    def _get_redis_client(self):
        """Get Redis client for OAuth state storage"""
        if self._redis_client is None:
            try:
                import redis
                import ssl
                from app.config import settings
                # Configure SSL for Redis connection
                ssl_context = ssl.create_default_context()
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
                
                self._redis_client = redis.from_url(
                    settings.REDIS_URL, 
                    decode_responses=True,
                    ssl_cert_reqs=ssl.CERT_NONE,
                    ssl_ca_certs=None,
                    ssl_check_hostname=False
                )
            except Exception as e:
                print(f"Failed to create Redis client: {e}")
                self._redis_client = False  # Mark as failed to avoid retrying
        return self._redis_client if self._redis_client is not False else None
    
    def generate_state(self, user_id: int, provider: str) -> str:
        """Generate a secure OAuth state token"""
        state = secrets.token_urlsafe(32)
        state_data = {
            'user_id': user_id,
            'provider': provider,
            'expires_at': datetime.utcnow() + timedelta(minutes=10)
        }
        
        redis_client = self._get_redis_client()
        if redis_client:
            # Store in Redis with 10 minute expiration
            import json
            serialized_data = state_data.copy()
            serialized_data['expires_at'] = serialized_data['expires_at'].isoformat()
            redis_client.setex(f"oauth_state:{state}", 600, json.dumps(serialized_data))
        else:
            # Fallback to in-memory storage
            self.oauth_states[state] = state_data
        
        return state
    
    def validate_state(self, state: str) -> Optional[Dict[str, Any]]:
        """Validate and retrieve OAuth state"""
        redis_client = self._get_redis_client()
        if redis_client:
            import json
            data = redis_client.get(f"oauth_state:{state}")
            if not data:
                return None
            
            state_data = json.loads(data)
            # Check expiration
            expires_at = datetime.fromisoformat(state_data['expires_at'].replace('Z', '+00:00'))
            if datetime.utcnow() > expires_at:
                redis_client.delete(f"oauth_state:{state}")
                return None
            
            return state_data
        else:
            # Fallback to in-memory storage
            if state not in self.oauth_states:
                return None
            
            state_data = self.oauth_states[state]
            
            # Check expiration
            if datetime.utcnow() > state_data['expires_at']:
                del self.oauth_states[state]
                return None
            
            return state_data
    
    def cleanup_state(self, state: str):
        """Remove used state token"""
        redis_client = self._get_redis_client()
        if redis_client:
            redis_client.delete(f"oauth_state:{state}")
        else:
            # Fallback to in-memory storage
            if state in self.oauth_states:
                del self.oauth_states[state]


class OAuthTokenExchanger:
    """Handles OAuth token exchange for different providers"""
    
    @staticmethod
    async def exchange_code_for_token(
        provider: str,
        code: str,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        token_url: str,
        **extra_params
    ) -> Dict[str, Any]:
        """
        Exchange authorization code for access token
        
        Args:
            provider: Provider name (github, jira, confluence, slack)
            code: Authorization code from OAuth callback
            client_id: OAuth client ID
            client_secret: OAuth client secret
            redirect_uri: Redirect URI used in authorization
            token_url: Token exchange endpoint URL
            **extra_params: Additional parameters for token exchange
        
        Returns:
            Token response data
        """
        data = {
            'client_id': client_id,
            'client_secret': client_secret,
            'code': code,
            'redirect_uri': redirect_uri,
            **extra_params
        }
        
        headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(token_url, data=data, headers=headers)
            response.raise_for_status()
            return response.json()
    
    @staticmethod
    async def get_user_info(
        provider: str,
        access_token: str,
        user_info_url: str,
        headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Fetch user information using access token
        
        Args:
            provider: Provider name
            access_token: OAuth access token
            user_info_url: User info endpoint URL
            headers: Additional headers
        
        Returns:
            User information
        """
        auth_headers = {
            'Authorization': f'Bearer {access_token}',
            'Accept': 'application/json'
        }
        
        if headers:
            auth_headers.update(headers)
        
        async with httpx.AsyncClient() as client:
            response = await client.get(user_info_url, headers=auth_headers)
            response.raise_for_status()
            return response.json()


class BrydgeManager:
    """Manages brydge creation, updates, and lifecycle"""
    
    @staticmethod
    def create_or_update_brydge(
        db: Session,
        user: User,
        provider: str,
        access_token: str,
        user_info: Dict[str, Any],
        refresh_token: Optional[str] = None,
        token_expires_at: Optional[datetime] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> Brydge:
        """
        Create or update a brydge for a user
        
        Args:
            db: Database session
            user: User object
            provider: Brydge provider name
            access_token: OAuth access token
            user_info: User information from OAuth provider
            refresh_token: Optional refresh token
            token_expires_at: Optional token expiration
            config: Optional additional configuration
        
        Returns:
            Brydge object
        """
        # Check if brydge already exists
        existing_brydge = db.query(Brydge).filter(
            Brydge.user_id == user.id,
            Brydge.brydge_type == provider
        ).first()
        
        if existing_brydge:
            # Update existing brydge
            existing_brydge.access_token = access_token
            existing_brydge.refresh_token = refresh_token
            existing_brydge.token_expires_at = token_expires_at
            existing_brydge.brydge_config = config or {}
            existing_brydge.is_active = True
            existing_brydge.sync_status = "pending"
            existing_brydge.sync_progress = 0
            existing_brydge.sync_error = None
            db.commit()
            db.refresh(existing_brydge)
            return existing_brydge
        else:
            # Create new brydge
            new_brydge = Brydge(
                user_id=user.id,
                brydge_type=provider,
                access_token=access_token,
                refresh_token=refresh_token,
                token_expires_at=token_expires_at,
                brydge_config=config or {},
                is_active=True,
                sync_status="pending",
                sync_progress=0
            )
            db.add(new_brydge)
            db.commit()
            db.refresh(new_brydge)
            return new_brydge
    
    @staticmethod
    def cleanup_brydge_data(db: Session, brydge_id: int):
        """
        Clean up all data associated with a brydge
        
        Args:
            db: Database session
            brydge_id: ID of the brydge to clean up
        """
        from app.models.document import Document
        from app.db.vector_store import get_vector_store
        
        try:
            # Get all documents associated with this brydge
            documents = db.query(Document).filter(Document.brydge_id == brydge_id).all()
            
            # Delete from vector store
            for doc in documents:
                if doc.vector_id:
                    try:
                        get_vector_store().delete_document(doc.vector_id)
                    except Exception as vector_error:
                        print(f"Warning: Failed to delete document {doc.vector_id} from vector store: {vector_error}")
            
            # Delete document records from database
            db.query(Document).filter(Document.brydge_id == brydge_id).delete()
            
            print(f"Cleaned up {len(documents)} documents for brydge {brydge_id}")
            
        except Exception as e:
            print(f"Error during brydge cleanup: {e}")
            db.rollback()
            raise


class ContentEnhancer:
    """Utilities for enhancing content for better searchability"""
    
    @staticmethod
    def create_enhanced_content(
        content: str,
        title: str = "",
        url: str = "",
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create enhanced content combining title, metadata, and content for better searchability
        
        Args:
            content: Original content
            title: Document title
            url: Document URL
            metadata: Additional metadata
        
        Returns:
            Enhanced content string
        """
        if metadata is None:
            metadata = {}
        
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
        
        # Add repository info if available (for GitHub)
        if 'repository' in metadata:
            repo_data = metadata['repository']
            if isinstance(repo_data, dict) and 'full_name' in repo_data:
                enhanced_parts.append(f"Repository: {clean_text(repo_data['full_name'])}")
        
        # Add author if available
        if 'author' in metadata:
            author_data = metadata['author']
            if isinstance(author_data, dict) and 'login' in author_data:
                enhanced_parts.append(f"Author: {clean_text(author_data['login'])}")
        
        # Add language if available
        if 'language' in metadata:
            enhanced_parts.append(f"Language: {clean_text(metadata['language'])}")
        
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


# Global instances
oauth_state_manager = OAuthStateManager()
token_exchanger = OAuthTokenExchanger()
brydge_manager = BrydgeManager()
content_enhancer = ContentEnhancer()
