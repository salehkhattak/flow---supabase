#!/usr/bin/env python3
"""
Health check script for Brydge deployment
"""
import os
import sys
import requests
import time

def check_health(app_url):
    """Check if the app is healthy"""
    try:
        response = requests.get(f"{app_url}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print("✅ Health check passed!")
            print(f"   Status: {data.get('status', 'unknown')}")
            print(f"   Database: {data.get('database', 'unknown')}")
            print(f"   Vector DB: {data.get('vector_db', 'unknown')}")
            print(f"   Redis: {data.get('redis', 'unknown')}")
            return True
        else:
            print(f"❌ Health check failed with status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Health check failed: {e}")
        return False

def main():
    app_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    
    print(f"🔍 Checking health of {app_url}")
    
    # Wait a bit for the app to start
    print("⏳ Waiting 10 seconds for app to start...")
    time.sleep(10)
    
    if check_health(app_url):
        print("🎉 App is healthy and ready!")
        sys.exit(0)
    else:
        print("💥 App health check failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
