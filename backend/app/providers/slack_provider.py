"""
Slack OAuth provider implementation (template)
"""
from typing import Dict, Any
from app.api.oauth_base import BaseOAuthProvider


class SlackProvider(BaseOAuthProvider):
    """Slack OAuth provider"""
    
    def __init__(self):
        super().__init__("slack")
    
    def get_authorize_url(self, state: str) -> str:
        """Get Slack OAuth authorization URL"""
        user_scopes = self.get_user_scopes()
        bot_scopes = self.get_scopes()
        params = [
            ("client_id", self.get_client_id()),
            ("redirect_uri", self.get_redirect_uri()),
            ("state", state),
            ("response_type", "code"),
        ]
        if bot_scopes:
            params.append(("scope", ",".join(bot_scopes)))
        if user_scopes:
            params.append(("user_scope", ",".join(user_scopes)))

        # Build query string manually to omit empty params
        from urllib.parse import urlencode
        query = urlencode(params)
        return f"https://slack.com/oauth/v2/authorize?{query}"
    
    def get_token_url(self) -> str:
        """Get Slack token exchange URL"""
        return "https://slack.com/api/oauth.v2.access"

    def get_extra_token_params(self) -> Dict[str, Any]:
        """Extra params for Slack token exchange"""
        return {"grant_type": "authorization_code"}
    
    def get_user_info_url(self) -> str:
        """Get Slack user info URL"""
        # Use auth.test to retrieve team_id and user_id with OAuth v2 token
        return "https://slack.com/api/auth.test"
    
    def get_scopes(self) -> list:
        """Get Slack OAuth scopes"""
        # For user-token flow, bot scopes are optional; start with none to avoid invalid_scope
        return []

    def get_user_scopes(self) -> list:
        """User token scopes to access user-visible history across conversations"""
        # Required scopes for accessing conversations and messages
        return [
            "channels:read",      # View basic information about public channels
            "groups:read",        # View basic information about private channels
            "im:read",           # View basic information about direct messages
            "mpim:read",         # View basic information about group direct messages
            "users:read",        # View people in a workspace
            "channels:history",   # View messages in public channels
            "groups:history",     # View messages in private channels
            "im:history",        # View messages in direct messages
            "mpim:history",      # View messages in group direct messages
            "im:write"           # Start direct messages with people
        ]
    
    def get_redirect_uri(self) -> str:
        """Get Slack redirect URI"""
        from app.config import settings
        return f"{settings.BACKEND_URL}/api/oauth/slack/callback"
    
    def parse_user_info(self, user_info: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Slack user info into standard format"""
        # auth.test returns: ok, url, team, user, team_id, user_id
        return {
            "username": user_info.get("user", ""),
            "full_name": user_info.get("user", ""),
            "email": "",
            "avatar_url": "",
            "slack_id": user_info.get("user_id", ""),
            "team_id": user_info.get("team_id", ""),
            "team_name": user_info.get("team", "")
        }

    def select_access_token(self, token_response: Dict[str, Any]) -> str | None:
        """Prefer user token (authed_user.access_token) when present"""
        authed_user = token_response.get("authed_user") or {}
        return authed_user.get("access_token") or token_response.get("access_token")
