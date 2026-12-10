"""
Provider registry for managing OAuth providers
"""
from typing import Dict, Type
from app.api.oauth_base import BaseOAuthProvider, create_oauth_router


class ProviderRegistry:
    """Registry for OAuth providers"""
    
    def __init__(self):
        self._providers: Dict[str, BaseOAuthProvider] = {}
        self._routers: Dict[str, any] = {}
    
    def register_provider(self, provider: BaseOAuthProvider):
        """Register an OAuth provider"""
        self._providers[provider.provider_name] = provider
        self._routers[provider.provider_name] = create_oauth_router(provider)
    
    def get_provider(self, name: str) -> BaseOAuthProvider:
        """Get a registered provider by name"""
        if name not in self._providers:
            raise ValueError(f"Provider '{name}' not registered")
        return self._providers[name]
    
    def get_router(self, name: str):
        """Get a router for a provider by name"""
        if name not in self._routers:
            raise ValueError(f"Router for provider '{name}' not registered")
        return self._routers[name]
    
    def get_all_routers(self) -> Dict[str, any]:
        """Get all registered routers"""
        return self._routers.copy()
    
    def list_providers(self) -> list:
        """List all registered provider names"""
        return list(self._providers.keys())


# Global registry instance
provider_registry = ProviderRegistry()


def register_all_providers():
    """Register all available providers"""
    from app.providers.github_provider import GitHubProvider
    from app.providers.jira_provider import JiraProvider
    from app.providers.confluence_provider import ConfluenceProvider
    from app.providers.slack_provider import SlackProvider
    
    # Register providers
    provider_registry.register_provider(GitHubProvider())
    provider_registry.register_provider(JiraProvider())
    provider_registry.register_provider(ConfluenceProvider())
    provider_registry.register_provider(SlackProvider())


def get_provider_router(provider_name: str):
    """Get a router for a specific provider"""
    return provider_registry.get_router(provider_name)


def get_all_provider_routers():
    """Get all provider routers"""
    return provider_registry.get_all_routers()
