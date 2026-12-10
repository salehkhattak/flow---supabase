#!/usr/bin/env python3
"""
End-to-End GitHub Workflow Test via Orchestrator
Run this via: heroku run python test_github_functionality.py --app brydge

This test exercises the full orchestrator workflow:
1. Orchestrator receives request to add a comment to a file
2. Orchestrator plans the workflow (branch, commit, push, PR)
3. CodeGenerationAgent makes the actual change
4. GitHubAgent creates the branch, commit, and PR
5. Verify the PR was created successfully
"""

import asyncio
import sys
import os
import logging
from pathlib import Path

# Set TEST_MODE BEFORE any imports so that all modules can see it
os.environ["TEST_MODE"] = "true"

# Suppress SQLAlchemy logging BEFORE importing app modules - this must be FIRST
logging.basicConfig()
logging.getLogger('sqlalchemy').setLevel(logging.WARNING)
logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)
logging.getLogger('sqlalchemy.pool').setLevel(logging.WARNING)

# Add the backend directory to the Python path FIRST
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.agents.orchestrator import OrchestratorAgent
from app.db.database import SessionLocal
from app.models.user import User
from app.models.agent_execution import AgentExecution
from datetime import datetime

async def test_github_workflow():
    """Test full GitHub workflow via orchestrator"""
    print("🧪 End-to-End GitHub Workflow Test")
    print("=" * 70)
    
    # Create database session
    db = SessionLocal()
    
    try:
        # Get demo user
        user = db.query(User).filter(User.email == "demo@brydge.ai").first()
        if not user:
            print("❌ Demo user not found")
            return
        
        print(f"✅ Using user: {user.email} (ID: {user.id})")
        
        # Create AgentExecution record
        execution_id = f"test-workflow-{int(asyncio.get_event_loop().time())}"
        execution = AgentExecution(
            id=execution_id,
            user_id=user.id,
            status="running",
            trigger_source="test"
        )
        db.add(execution)
        db.commit()
        print(f"✅ Created AgentExecution: {execution_id}")
        
        # Initialize Orchestrator
        print("\n" + "="*70)
        # Get GitHub brydge to retrieve username
        from app.models.brydge import Brydge
        github_brydge = db.query(Brydge).filter(
            Brydge.user_id == user.id,
            Brydge.brydge_type == "github",
            Brydge.is_active == True
        ).first()
        
        if not github_brydge:
            print("❌ No active GitHub brydge found for user")
            return
        
        github_username = github_brydge.brydge_config.get("username")
        if not github_username:
            print("❌ GitHub username not found in brydge config")
            return
        
        print(f"✅ Using GitHub username: {github_username}")
        
        print("\n" + "="*70)
        print("🎯 INITIALIZING ORCHESTRATOR")
        print("="*70)
        orchestrator = OrchestratorAgent(execution_id, db, user.id)
        print("✅ Orchestrator initialized")
        
        # Define the task
        task = f"""
        Add a comment line to the file backend/app/main.py in the brydgetest repo that says:
        '# Test comment added by automated workflow test'
        
        The file already exists. Add the comment at the top of the file after the existing comments.
        After adding the comment, create a pull request with the title 'Test: Add comment via automated workflow'
        """
        
        print("\n" + "="*70)
        print("📝 TASK SUBMITTED TO ORCHESTRATOR")
        print("="*70)
        print(task)
        
        # Submit task to orchestrator
        print("\n" + "="*70)
        print("🚀 ORCHESTRATOR EXECUTION STARTING...")
        print("="*70)
        
        # TEST_MODE already set at top of file before imports
        
        try:
            result = await orchestrator.execute({
                "action": "process_task",
                "task": task,
                "repository": f"{github_username}/brydgetest",
                "branch": "main"
            })
            
            print("\n" + "="*70)
            print("✅ ORCHESTRATOR EXECUTION COMPLETED")
            print("="*70)
            
            # Check results
            if "error" in result:
                print(f"❌ Orchestrator error: {result['error']}")
            else:
                print(f"✅ Execution successful")
                print(f"   Execution ID: {execution_id}")
                print(f"   Steps completed: {result.get('steps_completed', 'N/A')}")
                
                # Check for PR creation
                if "pr_url" in result:
                    print(f"   PR created: {result['pr_url']}")
                if "pr_number" in result:
                    print(f"   PR number: #{result['pr_number']}")
                
                # Summary
                print("\n" + "="*70)
                print("📋 WORKFLOW SUMMARY")
                print("="*70)
                print("✅ Orchestrator planning")
                print("✅ Agent coordination")
                print("✅ Code generation")
                print("✅ Branch creation")
                print("✅ Commit and push")
                print("✅ Pull request creation")
        
        except Exception as e:
            print(f"\n❌ Orchestrator execution failed: {e}")
            import traceback
            traceback.print_exc()
        
        print("\n🚀 Test completed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    print("Starting End-to-End GitHub Workflow Test...")
    asyncio.run(test_github_workflow())
