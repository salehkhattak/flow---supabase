"""
GitHub OAuth Provider - GitHub Integration Implementation

This module implements the GitHub OAuth provider using the BaseOAuthProvider interface.
It handles GitHub-specific OAuth 2.0 flow configuration and user data parsing.

GitHub OAuth Flow:
1. Authorization: Redirects to GitHub's OAuth authorization page
2. Callback: Handles GitHub's callback with authorization code
3. Token Exchange: Exchanges code for access token
4. User Info: Fetches GitHub user profile and repository access
5. Brydge Creation: Creates a GitHub brydge for the authenticated user

Required GitHub OAuth App Configuration:
- Client ID and Secret from GitHub Developer Settings
- Authorization callback URL: {BACKEND_URL}/api/oauth/github/callback
- Scopes: repo (read repository data), read:user (user profile), user:email (email access)

The provider requests repository access to enable syncing of GitHub repositories,
issues, pull requests, and code files into the knowledge base.
"""
from typing import Dict, Any
from app.api.oauth_base import BaseOAuthProvider


class GitHubProvider(BaseOAuthProvider):
    """GitHub OAuth provider"""
    
    def __init__(self):
        super().__init__("github")
    
    def get_authorize_url(self, state: str) -> str:
        """Get GitHub OAuth authorization URL"""
        return (
            f"https://github.com/login/oauth/authorize"
            f"?client_id={self.get_client_id()}"
            f"&redirect_uri={self.get_redirect_uri()}"
            f"&scope={','.join(self.get_scopes())}"
            f"&state={state}"
            f"&prompt=consent"
        )
    
    def get_token_url(self) -> str:
        """Get GitHub token exchange URL"""
        return "https://github.com/login/oauth/access_token"
    
    def get_user_info_url(self) -> str:
        """Get GitHub user info URL"""
        return "https://api.github.com/user"
    
    def get_scopes(self) -> list:
        """Get GitHub OAuth scopes"""
        return ["repo", "read:user", "user:email"]
    
    def get_redirect_uri(self) -> str:
        """Get GitHub redirect URI"""
        from app.config import settings
        return f"{settings.BACKEND_URL}/api/oauth/github/callback"
    
    def parse_user_info(self, user_info: Dict[str, Any]) -> Dict[str, Any]:
        """Parse GitHub user info into standard format"""
        return {
            "username": user_info.get("login", ""),
            "full_name": user_info.get("name", ""),
            "email": user_info.get("email", ""),
            "avatar_url": user_info.get("avatar_url", ""),
            "github_id": user_info.get("id"),
            "repos_url": user_info.get("repos_url", ""),
            "type": user_info.get("type", "User")
        }
