"""
Unified OAuth router that dynamically includes all registered providers
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.user import User
from app.models.brydge import Brydge
from app.api.auth import get_current_user
from app.providers.registry import register_all_providers, get_all_provider_routers


# Register all providers
register_all_providers()

# Create main OAuth router
router = APIRouter()

# Include all provider routers without adding an extra provider prefix
# Provider routers already include paths like "/{provider}/authorize"
provider_routers = get_all_provider_routers()
for provider_name, provider_router in provider_routers.items():
    router.include_router(provider_router, tags=[f"OAuth-{provider_name}"])


@router.get("/status")
async def oauth_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get OAuth connection status for all providers
    """
    # Get all brydges for the current user
    brydges = db.query(Brydge).filter(Brydge.user_id == current_user.id).all()
    
    # Create status dictionary
    status = {}
    for brydge in brydges:
        status[brydge.brydge_type] = {
            "connected": True,
            "active": brydge.is_active,
            "last_sync": brydge.last_sync_at.isoformat() if brydge.last_sync_at else None,
            "sync_status": brydge.sync_status,
            "sync_progress": brydge.sync_progress
        }
    
    # Add unconnected providers
    available_providers = ["github", "jira", "confluence", "slack"]
    for provider in available_providers:
        if provider not in status:
            status[provider] = {
                "connected": False,
                "active": False,
                "last_sync": None,
                "sync_status": "not_connected",
                "sync_progress": 0
            }
    
    return status


@router.get("/providers")
async def list_providers():
    """
    List all available OAuth providers
    """
    from app.providers.registry import provider_registry
    return {
        "providers": provider_registry.list_providers(),
        "endpoints": {
            provider: {
                "authorize": f"/api/oauth/{provider}/authorize",
                "callback": f"/api/oauth/{provider}/callback",
                "disconnect": f"/api/oauth/{provider}/disconnect"
            }
            for provider in provider_registry.list_providers()
        }
    }
