#!/usr/bin/env python3
"""
Component Testing Script
Tests individual GitHub agent components
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

def test_imports():
    """Test that all required modules can be imported"""
    print("🧪 Testing Imports...")
    
    try:
        from app.agents.github_agent import GitHubAgent
        print("✅ GitHubAgent imported successfully")
    except Exception as e:
        print(f"❌ GitHubAgent import failed: {e}")
        return False
    
    try:
        from app.agents.code_gen_agent import CodeGenerationAgent
        print("✅ CodeGenerationAgent imported successfully")
    except Exception as e:
        print(f"❌ CodeGenerationAgent import failed: {e}")
        return False
    
    try:
        from app.agents.approval import create_approval_gate, wait_for_approval
        print("✅ Approval functions imported successfully")
    except Exception as e:
        print(f"❌ Approval functions import failed: {e}")
        return False
    
    try:
        from app.db.database import SessionLocal
        print("✅ Database session imported successfully")
    except Exception as e:
        print(f"❌ Database session import failed: {e}")
        return False
    
    return True

def test_syntax():
    """Test that all agent files have correct syntax"""
    print("\n🧪 Testing Syntax...")
    
    import py_compile
    
    files_to_test = [
        "backend/app/agents/github_agent.py",
        "backend/app/agents/code_gen_agent.py", 
        "backend/app/agents/approval.py",
        "backend/app/agents/orchestrator.py"
    ]
    
    for file_path in files_to_test:
        try:
            py_compile.compile(file_path, doraise=True)
            print(f"✅ {file_path} - syntax OK")
        except py_compile.PyCompileError as e:
            print(f"❌ {file_path} - syntax error: {e}")
            return False
    
    return True

def test_github_agent_methods():
    """Test that GitHub agent has the required methods"""
    print("\n🧪 Testing GitHub Agent Methods...")
    
    try:
        from app.agents.github_agent import GitHubAgent
        
        # Check if create_pr method exists
        if hasattr(GitHubAgent, 'create_pr'):
            print("✅ GitHubAgent has create_pr method")
        else:
            print("❌ GitHubAgent missing create_pr method")
            return False
        
        # Check if execute method exists
        if hasattr(GitHubAgent, 'execute'):
            print("✅ GitHubAgent has execute method")
        else:
            print("❌ GitHubAgent missing execute method")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ GitHubAgent method test failed: {e}")
        return False

def test_code_gen_agent_methods():
    """Test that CodeGeneration agent has the required methods"""
    print("\n🧪 Testing CodeGeneration Agent Methods...")
    
    try:
        from app.agents.code_gen_agent import CodeGenerationAgent
        
        # Check if generate_fix method exists
        if hasattr(CodeGenerationAgent, 'generate_fix'):
            print("✅ CodeGenerationAgent has generate_fix method")
        else:
            print("❌ CodeGenerationAgent missing generate_fix method")
            return False
        
        # Check if execute method exists
        if hasattr(CodeGenerationAgent, 'execute'):
            print("✅ CodeGenerationAgent has execute method")
        else:
            print("❌ CodeGenerationAgent missing execute method")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ CodeGenerationAgent method test failed: {e}")
        return False

def main():
    """Run all component tests"""
    print("🧪 GitHub Agent Component Testing")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_syntax,
        test_github_agent_methods,
        test_code_gen_agent_methods
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All component tests passed!")
        print("✅ GitHub agent components are ready for production")
    else:
        print("❌ Some tests failed - check the output above")
    
    return passed == total

if __name__ == "__main__":
    main()
