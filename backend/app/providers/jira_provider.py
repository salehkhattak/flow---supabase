"""
Jira OAuth provider implementation (template)
"""
from typing import Dict, Any
from app.api.oauth_base import BaseOAuthProvider


class JiraProvider(BaseOAuthProvider):
    """Jira OAuth provider"""
    
    def __init__(self):
        super().__init__("jira")
    
    def get_authorize_url(self, state: str) -> str:
        """Get Jira OAuth authorization URL"""
        # Jira OAuth URL structure (adjust based on your Jira instance)
        return (
            f"https://your-domain.atlassian.net/oauth/authorize"
            f"?client_id={self.get_client_id()}"
            f"&redirect_uri={self.get_redirect_uri()}"
            f"&scope={','.join(self.get_scopes())}"
            f"&state={state}"
            f"&response_type=code"
        )
    
    def get_token_url(self) -> str:
        """Get Jira token exchange URL"""
        return "https://your-domain.atlassian.net/oauth/token"
    
    def get_user_info_url(self) -> str:
        """Get Jira user info URL"""
        return "https://your-domain.atlassian.net/rest/api/3/myself"
    
    def get_scopes(self) -> list:
        """Get Jira OAuth scopes"""
        return ["read:jira-work", "read:jira-user", "write:jira-work"]
    
    def get_redirect_uri(self) -> str:
        """Get Jira redirect URI"""
        from app.config import settings
        return f"{settings.BACKEND_URL}/api/oauth/jira/callback"
    
    def parse_user_info(self, user_info: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Jira user info into standard format"""
        return {
            "username": user_info.get("name", ""),
            "full_name": user_info.get("displayName", ""),
            "email": user_info.get("emailAddress", ""),
            "avatar_url": user_info.get("avatarUrls", {}).get("48x48", ""),
            "jira_id": user_info.get("accountId", ""),
            "account_type": user_info.get("accountType", "atlassian"),
            "timezone": user_info.get("timeZone", "")
        }
