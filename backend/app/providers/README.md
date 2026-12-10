# OAuth Provider Framework

This framework provides reusable OAuth utilities and provider implementations for brydge integrations.

## Architecture

### Core Components

1. **OAuth Utils** (`app/utils/oauth_utils.py`)
   - `OAuthStateManager`: Manages OAuth state tokens for security
   - `OAuthTokenExchanger`: Handles token exchange for different providers
   - `BrydgeManager`: Manages brydge creation, updates, and lifecycle
   - `ContentEnhancer`: Utilities for enhancing content for better searchability

2. **Base OAuth Provider** (`app/api/oauth_base.py`)
   - `BaseOAuthProvider`: Abstract base class for OAuth providers
   - `create_oauth_router()`: Factory function to create OAuth routers

3. **Provider Registry** (`app/providers/registry.py`)
   - `ProviderRegistry`: Manages registered OAuth providers
   - Automatic router generation for all providers

4. **Enhanced Base Brydge** (`app/brydges/base.py`)
   - Added content enhancement utilities
   - Standardized document format helpers

## Usage

### 1. Creating a New OAuth Provider

```python
# app/providers/my_provider.py
from app.api.oauth_base import BaseOAuthProvider

class MyProvider(BaseOAuthProvider):
    def __init__(self):
        super().__init__("my_provider")
    
    def get_authorize_url(self, state: str) -> str:
        return f"https://my-provider.com/oauth/authorize?client_id={self.get_client_id()}&state={state}"
    
    def get_token_url(self) -> str:
        return "https://my-provider.com/oauth/token"
    
    def get_user_info_url(self) -> str:
        return "https://my-provider.com/api/user"
    
    def get_scopes(self) -> list:
        return ["read", "write"]
    
    def parse_user_info(self, user_info: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "username": user_info.get("username"),
            "email": user_info.get("email"),
            # ... other fields
        }
```

### 2. Registering the Provider

```python
# In app/providers/registry.py
from app.providers.my_provider import MyProvider

def register_all_providers():
    # ... existing providers
    provider_registry.register_provider(MyProvider())
```

### 3. Adding Configuration

```python
# In app/config.py
class Settings(BaseSettings):
    # ... existing settings
    MY_PROVIDER_CLIENT_ID: str = ""
    MY_PROVIDER_CLIENT_SECRET: str = ""
```

### 4. Using in Brydge Implementation

```python
# app/brydges/my_brydge.py
from app.brydges.base import BaseBrydge

class MyBrydge(BaseBrydge):
    def fetch_data(self) -> List[Dict[str, Any]]:
        # Use self._make_request() for API calls
        data = self._make_request("GET", "https://api.my-provider.com/data")
        return data
    
    def parse_documents(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        documents = []
        for item in raw_data:
            doc = self.standardize_document(
                source_id=item["id"],
                title=item["title"],
                content=item["content"],
                url=item["url"],
                metadata=item["metadata"]
            )
            documents.append(doc)
        return documents
```

## Available Providers

### GitHub Provider (`github_provider.py`)
- **Scopes**: `repo`, `read:user`, `user:email`
- **Endpoints**: 
  - Authorize: `/api/oauth/github/authorize`
  - Callback: `/api/oauth/github/callback`
  - Disconnect: `/api/oauth/github/disconnect`

### Jira Provider (`jira_provider.py`) - Template
- **Scopes**: `read:jira-work`, `read:jira-user`, `write:jira-work`
- **Configuration**: Update domain in provider file
- **Endpoints**: 
  - Authorize: `/api/oauth/jira/authorize`
  - Callback: `/api/oauth/jira/callback`
  - Disconnect: `/api/oauth/jira/disconnect`

### Confluence Provider (`confluence_provider.py`) - Template
- **Scopes**: `read:confluence-content.all`, `read:confluence-user`
- **Configuration**: Update domain in provider file
- **Endpoints**: 
  - Authorize: `/api/oauth/confluence/authorize`
  - Callback: `/api/oauth/confluence/callback`
  - Disconnect: `/api/oauth/confluence/disconnect`

### Slack Provider (`slack_provider.py`) - Template
- **Scopes**: `channels:read`, `groups:read`, `im:read`, `mpim:read`, `users:read`
- **Endpoints**: 
  - Authorize: `/api/oauth/slack/authorize`
  - Callback: `/api/oauth/slack/callback`
  - Disconnect: `/api/oauth/slack/disconnect`

## Integration with Main App

To use the unified OAuth system, include the unified router in your main app:

```python
# In app/main.py
from app.api.oauth_unified import router as oauth_router

app.include_router(oauth_router, prefix="/api/oauth", tags=["OAuth"])
```

## Utility Functions

### Content Enhancement
```python
from app.utils.oauth_utils import content_enhancer

enhanced_content = content_enhancer.create_enhanced_content(
    content="Original content",
    title="Document Title",
    url="https://example.com/doc",
    metadata={"author": "John Doe", "language": "python"}
)
```

### Brydge Management
```python
from app.utils.oauth_utils import brydge_manager

# Create or update brydge
brydge = brydge_manager.create_or_update_brydge(
    db=db,
    user=user,
    provider="github",
    access_token="token",
    user_info={"username": "user", "email": "user@example.com"}
)

# Clean up brydge data
brydge_manager.cleanup_brydge_data(db, brydge.id)
```

## Security Features

1. **OAuth State Management**: Prevents CSRF attacks with secure state tokens
2. **Token Expiration**: Automatic cleanup of expired tokens
3. **User Verification**: Ensures OAuth callbacks are for authenticated users
4. **Data Cleanup**: Proper cleanup of user data when disconnecting

## Error Handling

The framework includes comprehensive error handling for:
- Invalid OAuth states
- Token exchange failures
- User verification failures
- Network errors during API calls

All errors are logged and return appropriate HTTP status codes to the client.
