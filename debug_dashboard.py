#!/usr/bin/env python3
"""
Debug script to check dashboard data issues
"""
import requests
import json
import sys

# Configuration
BASE_URL = "http://localhost:8000"
TEST_EMAIL = "test@example.com"  # Replace with your test email
TEST_PASSWORD = "testpassword"   # Replace with your test password

def login():
    """Login and get auth token"""
    login_data = {
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    }
    
    response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
    if response.status_code == 200:
        return response.json()["access_token"]
    else:
        print(f"Login failed: {response.status_code} - {response.text}")
        return None

def get_brydges(token):
    """Get user's brydges"""
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/api/brydges", headers=headers)
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Failed to get brydges: {response.status_code} - {response.text}")
        return None

def get_dashboard_actions(token):
    """Get dashboard actions"""
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/api/query/dashboard/actions", headers=headers)
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Failed to get actions: {response.status_code} - {response.text}")
        return None

def get_dashboard_digest(token):
    """Get dashboard digest"""
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/api/query/dashboard/digest", headers=headers)
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Failed to get digest: {response.status_code} - {response.text}")
        return None

def main():
    print("🔍 Debugging Dashboard Issues...")
    
    # Login
    print("\n1. Logging in...")
    token = login()
    if not token:
        sys.exit(1)
    print("✅ Login successful")
    
    # Get brydges
    print("\n2. Checking connected brydges...")
    brydges = get_brydges(token)
    if brydges:
        print(f"Found {len(brydges)} brydges:")
        for brydge in brydges:
            print(f"  - {brydge['brydge_type']}: {brydge['is_active']} (last sync: {brydge.get('last_sync_at', 'Never')})")
    else:
        print("❌ No brydges found")
        return
    
    # Get dashboard actions
    print("\n3. Checking dashboard actions...")
    actions = get_dashboard_actions(token)
    if actions:
        print(f"Found {len(actions['items'])} action items:")
        for i, item in enumerate(actions['items']):
            print(f"  {i+1}. [{item['priority']}] {item['source']} - {item['description'][:100]}...")
            if item.get('url'):
                print(f"      URL: {item['url']}")
    else:
        print("❌ No actions found")
    
    # Get dashboard digest
    print("\n4. Checking dashboard digest...")
    digest = get_dashboard_digest(token)
    if digest:
        print(f"Found {len(digest['items'])} digest items:")
        for i, item in enumerate(digest['items']):
            print(f"  {i+1}. {item['source']} - {item['title'][:100]}...")
    else:
        print("❌ No digest found")

if __name__ == "__main__":
    main()
