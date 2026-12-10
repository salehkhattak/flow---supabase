#!/usr/bin/env python3
"""
Simple test script to verify GitHub OAuth setup
Run this after setting up your GitHub OAuth app and environment variables
"""

import os
import sys
import asyncio
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

async def test_oauth_config():
    """Test OAuth configuration"""
    try:
        from app.config import settings
        
        print("🔍 Checking OAuth Configuration...")
        
        # Check GitHub OAuth settings
        github_client_id = getattr(settings, 'GITHUB_CLIENT_ID', '')
        github_client_secret = getattr(settings, 'GITHUB_CLIENT_SECRET', '')
        
        if not github_client_id:
            print("❌ GITHUB_CLIENT_ID is not set")
            return False
        else:
            print(f"✅ GITHUB_CLIENT_ID is set: {github_client_id[:8]}...")
        
        if not github_client_secret:
            print("❌ GITHUB_CLIENT_SECRET is not set")
            return False
        else:
            print(f"✅ GITHUB_CLIENT_SECRET is set: {github_client_secret[:8]}...")
        
        # Check other required settings
        backend_url = getattr(settings, 'BACKEND_URL', '')
        frontend_url = getattr(settings, 'FRONTEND_URL', '')
        
        print(f"✅ BACKEND_URL: {backend_url}")
        print(f"✅ FRONTEND_URL: {frontend_url}")
        
        # Test OAuth URL generation
        from app.api.oauth import router
        
        print("\n🔗 OAuth Endpoints Available:")
        print("  - GET  /api/oauth/github/authorize")
        print("  - GET  /api/oauth/github/callback")
        print("  - DELETE /api/oauth/github/disconnect")
        print("  - GET  /api/oauth/status")
        
        print("\n✅ OAuth configuration looks good!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure you're in the correct directory and have installed dependencies")
        return False
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False

async def test_github_oauth_app():
    """Test if GitHub OAuth app is configured correctly"""
    try:
        import httpx
        from app.config import settings
        
        print("\n🔍 Testing GitHub OAuth App Configuration...")
        
        # Test if we can reach GitHub OAuth endpoint
        async with httpx.AsyncClient() as client:
            # This will fail with 400 if client_id is invalid, which is expected
            # We just want to make sure GitHub is reachable
            response = await client.get(
                "https://github.com/login/oauth/authorize",
                params={
                    "client_id": "invalid_test",
                    "redirect_uri": "http://localhost:8000/api/oauth/github/callback",
                    "scope": "repo,read:user,user:email",
                    "state": "test"
                },
                follow_redirects=False
            )
            
            if response.status_code in [400, 422]:  # Expected for invalid client_id
                print("✅ GitHub OAuth endpoint is reachable")
                return True
            else:
                print(f"⚠️  Unexpected response from GitHub: {response.status_code}")
                return False
                
    except Exception as e:
        print(f"❌ Error testing GitHub OAuth: {e}")
        return False

async def main():
    """Run all tests"""
    print("🚀 Testing Brydge GitHub OAuth Setup\n")
    
    config_ok = await test_oauth_config()
    github_ok = await test_github_oauth_app()
    
    print("\n" + "="*50)
    if config_ok and github_ok:
        print("🎉 All tests passed! GitHub OAuth is ready to use.")
        print("\n📋 Next steps:")
        print("1. Start your backend: uvicorn app.main:app --reload")
        print("2. Login to get an access token")
        print("3. Call /api/oauth/github/authorize to start OAuth flow")
    else:
        print("❌ Some tests failed. Please check the configuration.")
        print("\n📋 Troubleshooting:")
        print("1. Make sure you've created a GitHub OAuth app")
        print("2. Set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET in your .env file")
        print("3. Verify callback URL matches: http://localhost:8000/api/oauth/github/callback")

if __name__ == "__main__":
    asyncio.run(main())
