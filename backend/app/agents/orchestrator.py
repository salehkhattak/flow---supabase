"""
Orchestrator Agent - LLM-Powered Workflow Coordinator (v1.0)

CURRENT ARCHITECTURE:
- The ONLY agent with LLM capabilities in the current system
- Uses global llm_service for all reasoning, planning, and decision-making
- Coordinates worker agents (GitHubAgent, SlackAgent) which are API clients
- Handles approval gates and human-in-the-loop workflows
- Manages execution state and WebSocket streaming

EVOLUTION PLAN (v2.0):
- Will evolve to coordinate with LLM-enabled worker agents
- Will focus on high-level coordination rather than detailed reasoning
- Will enable agent-to-agent communication and autonomous decision making
- Will become more of a "conductor" than a "central processor"

Current Role: Central LLM Coordinator + Workflow Manager
Future Role: High-Level Orchestrator + Agent Communication Hub
"""

from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
import uuid
import asyncio
import json
import re
from datetime import datetime
from app.agents.base import BaseAgent
from app.models.agent_execution import AgentExecution
from app.models.agent_step import AgentStep
from app.models.approval_gate import ApprovalGate
from app.services.llm import llm_service, orchestrator_llm_service
from app.api.websocket import manager, create_status_message, create_approval_message, create_error_message
from app.agents.approval import create_approval_gate, wait_for_approval
# from nat import Orchestrator as NATOrchestrator, Workflow  # Temporarily disabled
# from nat.cli.register_workflow import register_function  # Temporarily disabled
# from nat.profiler.decorators.function_tracking import track_function  # Temporarily disabled
from app.config import settings


# TODO: This JSON parser is for Nemotron reasoning model (which outputs <think> tags)
# Keeping it commented for future use when we switch to Nemotron for orchestrator
# def parse_llm_json_response(response: str, debug: bool = False) -> str:
#     """
#     Parse JSON from LLM response, handling various output formats.
#     
#     Supports:
#     - Plain JSON
#     - JSON in markdown code blocks
#     - JSON mixed with reasoning text (Nemotron <think> tags, etc.)
#     - JSON with explanatory text before/after
#     
#     Returns: Extracted JSON string ready for json.loads()
#     """
#     # Strategy 1: Look for JSON in markdown code blocks
#     json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
#     if json_match:
#         if debug:
#             print(f"   [Parser] Extracted JSON from markdown code block")
#         return json_match.group(1)
#     
#     # Strategy 2: Find complete JSON object by matching braces
#     # This handles responses like: "<think>reasoning text</think> {json here} more text"
#     first_brace = response.find('{')
#     if first_brace != -1:
#         # Count braces to find matching closing brace
#         brace_count = 0
#         json_end = -1
#         in_string = False
#         escape_next = False
#         
#         for i in range(first_brace, len(response)):
#             char = response[i]
#             
#             # Handle string literals (don't count braces inside strings)
#             if escape_next:
#                 escape_next = False
#                 continue
#             if char == '\\':
#                 escape_next = True
#                 continue
#             if char == '"':
#                 in_string = not in_string
#                 continue
#             
#             # Count braces only outside strings
#             if not in_string:
#                 if char == '{':
#                     brace_count += 1
#                 elif char == '}':
#                     brace_count -= 1
#                     if brace_count == 0:
#                         json_end = i + 1
#                         break
#         
#         if json_end != -1:
#             extracted = response[first_brace:json_end]
#             if debug:
#                 print(f"   [Parser] Extracted JSON object from response (brace matching)")
#             return extracted
#     
#     # Strategy 3: Return as-is and hope it's valid JSON
#     if debug:
#         print(f"   [Parser] No special formatting detected, using raw response")
#     return response


class NATOrchestratorWrapper:  # Temporarily a placeholder
    """Wrapper that bridges NAT Orchestrator with custom database/WebSocket infrastructure."""
    
    def __init__(self, execution_id: str, db: Session, user_id: int):
        # super().__init__(  # Temporarily disabled
        #     model=settings.NVIDIA_MODEL,
        #     api_key=settings.NVIDIA_API_KEY,
        #     base_url=settings.NVIDIA_BASE_URL
        # )
        
        self.execution_id = execution_id
        self.db = db
        self.user_id = user_id
        
        # Load execution record
        self.execution = db.query(AgentExecution).filter(
            AgentExecution.id == execution_id
        ).first()
    
    def track_step(self, step_number):
        """Context manager for tracking step execution (placeholder for NAT integration)."""
        class StepTracker:
            def __enter__(self):
                return self
            def __exit__(self, exc_type, exc_val, exc_tb):
                return False
        return StepTracker()


class OrchestratorAgent(BaseAgent):
    """
    Orchestrator Agent - Central LLM-Powered Workflow Coordinator
    
    CURRENT IMPLEMENTATION (v1.0):
    - The ONLY agent with LLM capabilities in the system
    - Uses global llm_service for all reasoning, planning, and decision-making
    - Coordinates worker agents (GitHubAgent, SlackAgent) which are API clients
    - Handles approval gates and human-in-the-loop workflows
    - Manages execution state and WebSocket streaming
    
    FUTURE IMPLEMENTATION (v2.0):
    - Will evolve to coordinate with LLM-enabled worker agents
    - Will focus on high-level coordination rather than detailed reasoning
    - Will enable agent-to-agent communication and autonomous decision making
    - Will become more of a "conductor" than a "central processor"
    
    Key Methods:
    - analyze_request: Use LLM to understand incoming requests
    - create_execution_plan: Generate structured execution plans with approval gates
    - execute_plan: Coordinate agent execution with error handling and retries
    - handle_approval: Manage human-in-the-loop approval workflows
    """
    def __init__(self, execution_id: str, db: Session, user_id: int):
        super().__init__(execution_id, db, user_id)
        # Load the AgentExecution record from database
        self.execution = self.db.query(AgentExecution).filter(
            AgentExecution.id == execution_id
        ).first()
        
        # Guard against missing execution
        if self.execution is None:
            raise ValueError(f"AgentExecution not found: {execution_id}")
        
        # Create NAT orchestrator wrapper
        self.nat_orchestrator = NATOrchestratorWrapper(execution_id, db, user_id)

    async def analyze_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the incoming request to understand what needs to be done."""
        await self.stream_thought("Analyzing request...")
        
        # Extract trigger context
        trigger_source = request.get("trigger_source", "direct_call")
        trigger_data = request.get("trigger_data", {})
        
        # If request has direct fields (task, repository, etc), use them
        if "task" in request:
            trigger_data = {
                "task": request.get("task"),
                "repository": request.get("repository"),
                "branch": request.get("branch"),
                "action": request.get("action")
            }
        
        # Build analysis prompt
        analysis_prompt = f"""
        Analyze this request and identify what needs to be done:
        
        Trigger Source: {trigger_source}
        Request Details: {json.dumps(trigger_data, indent=2)}
        
        Available Agent Types:
        - GitHubAgent: Repository operations, PR management, code analysis
        - SlackAgent: Message sending, channel management, notifications
        - JiraAgent: Issue management, project tracking, workflow automation
        - ConfluenceAgent: Documentation management, page creation/updates
        - WeaviateAgent: Vector search, knowledge retrieval, similarity queries
        - AnalysisAgent: Cross-source synthesis, root cause analysis, fix strategy generation with confidence scoring
        - CodeGenerationAgent: Generate code fixes using Claude Agent SDK, clone repositories, apply changes, create diffs and commit messages
        
        Please analyze and identify:
        1. What is the problem/task?
        2. What information is needed?
        3. What actions should be taken?
        4. What approvals are required?
        
        Return your analysis in a structured format.
        """
        
        # Print to stdout in test mode
        import os
        if os.getenv("TEST_MODE") == "true":
            print(f"🤖 [OrchestratorAgent] Calling LLM for request analysis...", flush=True)
            print(f"   Using model: {orchestrator_llm_service.model}", flush=True)
        
        # Call orchestrator LLM (reasoning model) for analysis
        analysis_result = await orchestrator_llm_service.generate_answer(
            query=analysis_prompt,
            system_prompt="You are an expert system analyst. Analyze requests and provide structured insights about what needs to be done.",
            max_tokens=300  # Reduced for faster response (analysis needs ~200 tokens)
        )
        
        # Print to stdout in test mode
        if os.getenv("TEST_MODE") == "true":
            print(f"✅ [OrchestratorAgent] LLM analysis complete", flush=True)
        
        # Parse and structure the analysis
        analysis = {
            "problem": "Task identified from trigger data",
            "information_needed": ["Context from trigger data"],
            "actions_required": ["Actions to be determined"],
            "approvals_required": ["Approvals to be determined"],
            "raw_analysis": analysis_result
        }
        
        await self.stream_thought(f"Analysis complete: {analysis['problem']}")
        
        # Update execution status and plan
        self.execution.status = "completed"
        self.execution.execution_plan = {
            "steps": [
                {
                    "step_number": 1,
                    "agent": "OrchestratorAgent",
                    "action": "analyze_request",
                    "status": "completed",
                    "result": analysis
                }
            ]
        }
        self.execution.completed_at = datetime.utcnow()
        self.db.commit()
        
        return analysis

    async def create_execution_plan(self, analysis: Dict[str, Any], request: Dict[str, Any]) -> Dict[str, Any]:
        """Create a structured execution plan based on the analysis."""
        await self.stream_thought("Creating execution plan...")
        
        # Build planning prompt
        # Extract repository from request context
        repository = request.get("repository", "")
        branch = request.get("branch", "main")
        
        planning_prompt = f"""
        Create a detailed execution plan for this task:
        
        Analysis: {json.dumps(analysis, indent=2)}
        
        Repository: {repository}
        Branch: {branch}
        
        IMPORTANT: 
        - Return ONLY valid JSON, no markdown or explanatory text
        - Use the repository value "{repository}" exactly as provided for ALL GitHub operations
        
        Example workflow for Adding Error Handling to a codebase:
        {{
            "steps": [
                {{
                    "step_number": 1,
                    "agent_name": "GitHubAgent",
                    "action": "create_branch",
                    "inputs": {{"repository": "owner/repo", "branch_name": "feature-branch", "base_branch": "main"}},
                    "requires_approval": false
                }},
                {{
                    "step_number": 2,
                    "agent_name": "GitHubAgent",
                    "action": "get_file_content",
                    "inputs": {{"repo": "owner/repo", "path": "main.py"}},
                    "requires_approval": false
                }},
                {{
                    "step_number": 3,
                    "agent_name": "CodeGenerationAgent",
                    "action": "generate_fix",
                    "inputs": {{"fix_strategy": {{"name": "Add error handling", "description": "Add error handling to improve robustness", "steps": ["Add try-catch blocks", "Log errors"], "affected_files": ["main.py"]}}, "repo_url": "https://github.com/owner/repo", "repo_name": "owner/repo", "branch": "feature-branch"}},
                    "requires_approval": true
                }},
                {{
                    "step_number": 4,
                    "agent_name": "GitHubAgent",
                    "action": "commit_and_push",
                    "inputs": {{"repository": "owner/repo", "branch": "feature-branch", "file_path": "main.py", "content": "generated code from step 3", "message": "Add error handling"}},
                    "requires_approval": false
                }},
                {{
                    "step_number": 5,
                    "agent_name": "GitHubAgent",
                    "action": "create_pr_simple",
                    "inputs": {{"repo": "owner/repo", "title": "Add error handling", "body": "Automated code generation", "head": "feature-branch", "base": "main"}},
                    "requires_approval": false
                }}
            ]
        }}
        
        Available Agents and Required Parameters:
        - GitHubAgent:
          * create_branch: {{"repository": "owner/repo", "branch_name": "feature-name", "base_branch": "main"}}
          * get_file_content: {{"repo": "owner/repo", "path": "file/path.py"}}
          * commit_and_push: {{"repository": "owner/repo", "branch": "branch-name", "file_path": "path/to/file", "content": "full file content with changes", "message": "commit message"}}
          * create_pr_simple: {{"repo": "owner/repo", "title": "PR title", "body": "PR description", "head": "branch-name", "base": "main"}}
          * get_blame_info: {{"repo": "owner/repo", "file_path": "file/path.py"}}
          * analyze_recent_commits: {{"repo": "owner/repo", "since": "7 days ago"}}
          * find_related_prs: {{"repo": "owner/repo", "branch": "branch-name"}}
        - CodeGenerationAgent:
          * generate_fix: {{"fix_strategy": {{"name": "Fix name", "description": "fix description", "steps": ["step1", "step2"], "affected_files": ["file.py"]}}, "repo_url": "https://github.com/owner/repo", "repo_name": "owner/repo", "branch": "branch-name"}}
          IMPORTANT: CodeGenerationAgent.generate_fix ONLY generates code changes locally. It does NOT commit or push to GitHub.
          You MUST follow it with GitHubAgent.commit_and_push to actually commit the changes to the repository.
        - SlackAgent:
          * send_notification: {{"channel": "#channel-name", "message": "notification text"}}
        
        Rules:
        1. Return ONLY the JSON object, no other text
        2. Use requires_approval: true for code changes (CodeGenerationAgent.generate_fix) and PR creation
        3. CRITICAL: ANY workflow involving code changes MUST start with GitHubAgent.create_branch as step 1
        4. CRITICAL: ALL file modifications MUST use CodeGenerationAgent.generate_fix - NEVER use GitHubAgent.commit_and_push for direct file modifications until after running generate_fix
        5. CRITICAL: After CodeGenerationAgent.generate_fix, you MUST add GitHubAgent.commit_and_push step to commit the changes
        6. After commit_and_push, use GitHubAgent.create_pr_simple to create pull request
        7. Correct workflow order for code changes: create_branch → get_file_content (if needed) → CodeGenerationAgent.generate_fix → commit_and_push → create_pr_simple
        8. Include ALL required parameters for each action (see parameter specs above)
        """
        
        # Print to stdout in test mode
        import os
        if os.getenv("TEST_MODE") == "true":
            print(f"🤖 [OrchestratorAgent] Calling LLM for execution planning...", flush=True)
            print(f"   Using model: {orchestrator_llm_service.model}", flush=True)
        
        # Call orchestrator LLM (reasoning model) for planning
        plan_result = await orchestrator_llm_service.generate_answer(
            query=planning_prompt,
            system_prompt="You are an expert workflow planner. You MUST respond with ONLY valid JSON, no markdown formatting, no explanatory text. Return a JSON object with a 'steps' array. Be concise.",
            max_tokens=500
        )
        
        # Print to stdout in test mode
        if os.getenv("TEST_MODE") == "true":
            print(f"✅ [OrchestratorAgent] LLM planning complete", flush=True)
            print(f"   Raw response length: {len(plan_result)} chars", flush=True)
        
        # TODO: Use parse_llm_json_response helper when switching to Nemotron
        # For now, Llama 70B returns clean JSON so we can parse directly
        # import os
        # debug = os.getenv("TEST_MODE") == "true"
        # plan_result = parse_llm_json_response(plan_result, debug=debug)
        
        try:
            plan = json.loads(plan_result.strip())
            
            # Validate that it contains a steps list
            if not isinstance(plan, dict) or "steps" not in plan:
                raise ValueError("Plan must contain 'steps' list")
            
            # Validate each step has required fields
            for i, step in enumerate(plan["steps"]):
                required_fields = ["step_number", "agent_name", "action", "inputs", "requires_approval"]
                for field in required_fields:
                    if field not in step:
                        raise ValueError(f"Step {i} missing required field: {field}")
            
            # Print the plan in test mode
            if os.getenv("TEST_MODE") == "true":
                print(f"📋 [OrchestratorAgent] Execution plan:", flush=True)
                for step in plan["steps"]:
                    print(f"   Step {step['step_number']}: {step['agent_name']}.{step['action']}", flush=True)
            
        except (json.JSONDecodeError, ValueError) as e:
            # Log the actual LLM response for debugging
            await self.stream_thought(f"Failed to parse LLM plan: {str(e)}")
            
            # Print to stdout in test mode
            import os
            if os.getenv("TEST_MODE") == "true":
                print(f"❌ [OrchestratorAgent] LLM returned invalid JSON", flush=True)
                print(f"   Error: {str(e)}", flush=True)
                print(f"   Raw LLM Response: {plan_result[:500]}", flush=True)  # First 500 chars
            
            # Instead of infinite recursion, return an error plan that aborts execution
            plan = {
                "steps": [
                    {
                        "step_number": 1,
                        "agent_name": "ErrorHandler",
                        "action": "abort",
                        "inputs": {
                            "error": f"Failed to create execution plan: {str(e)}",
                            "raw_response": plan_result[:200]
                        },
                        "requires_approval": False
                    }
                ]
            }
        
        # Save the plan to database
        self.execution.execution_plan = plan
        self.execution.status = "awaiting_approval"
        self.db.commit()
        
        # Stream the plan
        await manager.send_message(
            self.execution_id,
            create_status_message("plan_created", json.dumps(plan))
        )
        
        await self.stream_thought(f"Execution plan created with {len(plan['steps'])} steps")
        return plan

    async def execute_plan(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the plan step by step."""
        # Update execution status
        self.execution.status = "executing"
        self.db.commit()
        await manager.send_message(
            self.execution_id,
            create_status_message("executing", "Starting plan execution")
        )
        
        # TODO: NAT Workflow integration disabled for now
        # When NAT is re-enabled, uncomment:
        # workflow = Workflow(
        #     name=f"Execution-{self.execution_id}",
        #     steps=plan["steps"]
        # )
        # self.nat_orchestrator.register_workflow(workflow)
        
        execution_context = {}
        
        for step in plan["steps"]:
            await self.stream_thought(f"Executing step {step['step_number']}: {step['action']}")
            
            # Check if approval is required
            if step.get("requires_approval", False):
                approved = await self.wait_for_approval(step, execution_context)
                if not approved:
                    self.execution.status = "failed"
                    self.db.commit()
                    await manager.send_message(
                        self.execution_id,
                        create_status_message("failed", "Execution aborted by user")
                    )
                    return {"status": "failed", "reason": "User rejected approval"}
            
            # Execute the step
            try:
                # TODO: NAT tracking disabled - when re-enabled, wrap with:
                # with self.nat_orchestrator.track_step(step["step_number"]):
                
                # For now, simulate agent execution
                # In future phases, this will dynamically import and instantiate agents
                result = await self.simulate_agent_execution(step, execution_context)
                execution_context[step["agent_name"]] = result
                
                await self.stream_thought(f"Step {step['step_number']} completed successfully")
                
            except Exception as e:
                strategy = await self.handle_error(step, e)
                if strategy == "abort":
                    self.execution.status = "failed"
                    self.db.commit()
                    return {"status": "failed", "error": str(e)}
                elif strategy == "skip":
                    continue
                elif strategy == "retry":
                    # Retry logic would go here
                    await asyncio.sleep(5)
                    continue
        
        # Mark execution as completed
        self.execution.status = "completed"
        self.execution.completed_at = datetime.utcnow()
        self.db.commit()
        
        await manager.send_message(
            self.execution_id,
            create_status_message("completed", "Execution completed successfully")
        )
        
        return {"status": "completed", "results": execution_context}

    async def wait_for_approval(self, step: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Wait for user approval of a step."""
        await self.stream_thought("Waiting for approval...")
        
        # Create preview data based on step type
        preview_data = {
            "step": step,
            "context": context,
            "preview": f"Action: {step['action']} with inputs: {step['inputs']}"
        }
        
        # Create approval gate using middleware
        gate = await create_approval_gate(
            self.execution_id,
            self.db,
            self.__class__.__name__,
            step["action"],
            preview_data
        )
        
        # Wait for approval using middleware
        approved = await wait_for_approval(gate.id, self.db, timeout=1800)
        
        if approved:
            await self.stream_thought("Approval confirmed, continuing execution")
            return True
        else:
            await self.stream_thought("Approval rejected or timeout, aborting execution")
            return False

    async def handle_error(self, step: Dict[str, Any], error: Exception) -> str:
        """Handle errors during step execution."""
        await self.stream_thought(f"Error in step {step['step_number']}: {str(error)}")
        
        # Create error step
        error_step = AgentStep(
            id=str(uuid.uuid4()),
            execution_id=self.execution_id,
            agent_name=self.__class__.__name__,
            step_type="error",
            content={"error": str(error), "step": step},
            status="completed"
        )
        self.db.add(error_step)
        self.db.commit()
        
        # Stream error message
        await manager.send_message(
            self.execution_id,
            create_error_message(str(error), {"step": step})
        )
        
        # Determine retry strategy
        error_str = str(error).lower()
        if "network" in error_str or "timeout" in error_str:
            return "retry"
        elif "authentication" in error_str or "unauthorized" in error_str:
            return "abort"
        elif "validation" in error_str or "invalid" in error_str:
            return "skip"
        else:
            return "abort"

    async def simulate_agent_execution(self, step: Dict[str, Any], execution_context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the appropriate agent based on step configuration."""
        agent_name = step["agent_name"]
        action = step["action"]
        inputs = step.get("inputs", {})
        
        await self.stream_thought(f"Executing {agent_name} with action: {action}")
        
        # Handle ErrorHandler specially - just abort without trying to import
        if agent_name == "ErrorHandler":
            error_msg = inputs.get("error", "Unknown error")
            await self.stream_thought(f"ErrorHandler: {error_msg}")
            raise ValueError(error_msg)
        
        try:
            # Dynamically import agent by convention: agent_name maps to app.agents.{module}
            # Convert CamelCase agent name to snake_case module name
            # e.g., "GitHubAgent" -> "github_agent", "CodeGenerationAgent" -> "code_gen_agent"
            import re
            module_name = re.sub('(?!^)([A-Z]+)', r'_\1', agent_name).lower()
            
            # Import the agent module
            module_path = f"app.agents.{module_name}"
            
            try:
                module = __import__(module_path, fromlist=[agent_name])
                agent_class = getattr(module, agent_name)
            except (ImportError, AttributeError) as e:
                # If import fails, try alternative naming conventions
                # Some modules use different naming (e.g., weaviate_agent has WeaviateQueryAgent)
                await self.stream_thought(f"Could not import {agent_name} from {module_path}: {str(e)}")
                
                # Fallback: search all agent modules for the class
                import pkgutil
                import importlib
                from pathlib import Path
                
                agents_path = Path(__file__).parent
                found_class = None
                
                for importer, modname, ispkg in pkgutil.iter_modules([str(agents_path)]):
                    if ispkg:
                        continue
                    
                    try:
                        full_modname = f"app.agents.{modname}"
                        mod = importlib.import_module(full_modname)
                        if hasattr(mod, agent_name):
                            agent_class = getattr(mod, agent_name)
                            found_class = True
                            await self.stream_thought(f"Found {agent_name} in module {modname}")
                            break
                    except Exception:
                        continue
                
                if not found_class:
                    raise ValueError(f"Agent class {agent_name} not found in any module")
            
            # Instantiate agent with required parameters
            agent = agent_class(self.execution_id, self.db, self.user_id)
            
            # Build context for agent execution
            # All agents expect context with "action" key plus input parameters
            agent_context = {"action": action, **inputs}
            
            # Execute agent
            result = await agent.execute(agent_context)
            
            await self.stream_thought(f"{agent_name} completed successfully")
            return result
            
        except Exception as e:
            await self.stream_thought(f"Error executing {agent_name}: {str(e)}")
            raise

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Main entry point for orchestrator execution."""
        # Print to stdout in test mode
        import os
        if os.getenv("TEST_MODE") == "true":
            print(f"🚀 [OrchestratorAgent] execute() called with context: {context.get('action', 'unknown')}", flush=True)
        
        # Analyze the request
        analysis = await self.analyze_request(context)
        
        # Create execution plan (pass context for repository info)
        plan = await self.create_execution_plan(analysis, context)
        
        # Execute the plan
        results = await self.execute_plan(plan)
        
        return results
