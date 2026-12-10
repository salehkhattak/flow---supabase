"""
GitHub Agent - Specialized API Client (v1.0)

CURRENT ARCHITECTURE:
- This is a specialized API client that fetches and processes GitHub data
- NO LLM capabilities - pure data fetching and structured response generation
- All reasoning and decision-making is handled by the OrchestratorAgent
- Streams thoughts and actions via WebSocket for real-time visibility

EVOLUTION PLAN (v2.0):
- Will be enhanced with individual LLM capabilities for GitHub-specific reasoning
- Will be able to make autonomous decisions about GitHub operations
- Will have specialized knowledge about GitHub workflows, best practices, and patterns
- Will communicate directly with other agents for complex multi-platform workflows

Current Role: Data Fetcher + API Wrapper
Future Role: Autonomous GitHub Specialist Agent
"""

from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.agents.base import BaseAgent
from app.brydges.github import GitHubBrydge
from app.models.brydge import Brydge
from datetime import datetime, timedelta
import httpx
import base64
import json
import uuid
from pathlib import Path
# from nat.cli.register_workflow import register_function
# from nat.profiler.decorators.function_tracking import track_function
from app.agents.base import BaseAgent
from app.agents.code_gen_agent import CodeGenerationAgent
from app.agents.approval import create_approval_gate, wait_for_approval


class GitHubAgent(BaseAgent):
    """
    GitHub Agent - Specialized API Client for GitHub Operations
    
    CURRENT IMPLEMENTATION (v1.0):
    - Acts as a specialized API client for GitHub operations
    - Fetches data from GitHub API and returns structured responses
    - No LLM capabilities - all reasoning handled by OrchestratorAgent
    - Provides real-time streaming of operations via WebSocket
    
    FUTURE IMPLEMENTATION (v2.0):
    - Will have individual LLM capabilities for GitHub-specific reasoning
    - Will be able to make autonomous decisions about GitHub workflows
    - Will have specialized knowledge about Git best practices, code review patterns, etc.
    - Will communicate directly with other agents for complex workflows
    
    Methods:
    - analyze_recent_commits: Fetch and structure recent commit data
    - find_related_prs: Search for pull requests with filtering
    - get_file_content: Retrieve file contents with proper encoding handling
    - get_blame_info: Get blame information for specific files
    """
    def __init__(self, execution_id: str, db: Session, user_id: int):
        super().__init__(execution_id, db, user_id)
        
        # Query the database for the user's GitHub brydge
        self.brydge = db.query(Brydge).filter(
            Brydge.user_id == user_id,
            Brydge.brydge_type == "github",
            Brydge.is_active == True
        ).first()
        
        if not self.brydge:
            raise ValueError("No active GitHub brydge found for user. Please connect your GitHub account first.")
        
        # Instantiate GitHubBrydge with credentials
        self.github = GitHubBrydge(
            access_token=self.brydge.access_token,
            config=self.brydge.brydge_config
        )
        
        # Store base URL for direct API calls
        self.base_url = "https://api.github.com"

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Main entry point called by the orchestrator."""
        action = context.get("action")
        
        # Dispatch to appropriate method based on action
        if action == "analyze_recent_commits":
            return await self.analyze_recent_commits(context)
        elif action == "find_related_prs":
            return await self.find_related_prs(context)
        elif action == "get_file_content":
            return await self.get_file_content(context)
        elif action == "get_blame_info":
            return await self.get_blame_info(context)
        elif action == "create_pr":
            return await self.create_pr(context)
        elif action == "create_pr_simple":
            return await self.create_pr_simple(context)
        elif action == "create_branch":
            return await self.create_branch(context)
        elif action == "commit_and_push":
            return await self.commit_and_push(context)
        else:
            await self.stream_thought(f"Unknown action: {action}")
            raise ValueError(f"Unknown action: {action}")

        # @register_function
        # @track_function
    async def analyze_recent_commits(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze recent commits from a GitHub repository.
        
        Args:
            context: Dictionary containing:
                - repo (str): Repository in format 'owner/repo'
                - since (str, optional): Time period (e.g., '7 days ago'). Defaults to '7 days ago'.
                - limit (int, optional): Maximum number of commits. Defaults to 20.
        
        Returns:
            Dictionary with commits list, total count, and metadata.
        """
        """Analyze recent commits for a repository."""
        await self.stream_thought("Analyzing recent commits for repository...")
        
        # Extract parameters
        repo = context.get("repo")
        since = context.get("since", "7 days ago")
        limit = context.get("limit", 20)
        
        if not repo:
            raise ValueError("Repository parameter is required")
        
        # Parse repo into owner and repo_name
        if "/" not in repo:
            raise ValueError("Repository must be in format 'owner/repo'")
        owner, repo_name = repo.split("/", 1)
        
        # Start action
        step_id = await self.stream_action("analyze_recent_commits", {
            "repo": repo,
            "since": since,
            "limit": limit
        })
        
        try:
            # Calculate since_date
            since_date = None
            if since and since != "all":
                if "days ago" in since:
                    days = int(since.split()[0])
                    since_date = datetime.utcnow() - timedelta(days=days)
                elif "weeks ago" in since:
                    weeks = int(since.split()[0])
                    since_date = datetime.utcnow() - timedelta(weeks=weeks)
            
            # Fetch commits
            commits = self.github._fetch_commits(owner, repo_name, limit=limit)
            
            # Filter by date if specified
            if since_date:
                filtered_commits = []
                for commit in commits:
                    commit_date = datetime.fromisoformat(commit["commit"]["author"]["date"].replace("Z", "+00:00"))
                    if commit_date >= since_date:
                        filtered_commits.append(commit)
                commits = filtered_commits
            
            await self.stream_thought(f"Found {len(commits)} commits")
            
            # Build structured result
            result = {
                "repo": repo,
                "commits": [
                    {
                        "sha": commit["sha"],
                        "message": commit["commit"]["message"],
                        "author": commit["commit"]["author"]["name"],
                        "date": commit["commit"]["author"]["date"],
                        "url": commit["html_url"]
                    }
                    for commit in commits
                ],
                "total_count": len(commits),
                "since": since
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise

        # @register_function
        # @track_function
    async def find_related_prs(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Search for pull requests in a GitHub repository.
        
        Args:
            context: Dictionary containing:
                - repo (str): Repository in format 'owner/repo'
                - query (str, optional): Search term to filter PRs
                - state (str, optional): PR state ('open', 'closed', 'all'). Defaults to 'all'.
                - limit (int, optional): Maximum number of PRs. Defaults to 50.
        
        Returns:
            Dictionary with pull requests list, total count, and filters applied.
        """
        """Search for related pull requests."""
        await self.stream_thought("Searching for related pull requests...")
        
        # Extract parameters
        repo = context.get("repo")
        query = context.get("query")
        state = context.get("state", "all")
        limit = context.get("limit", 50)
        
        if not repo:
            raise ValueError("Repository parameter is required")
        
        # Parse repo into owner and repo_name
        if "/" not in repo:
            raise ValueError("Repository must be in format 'owner/repo'")
        owner, repo_name = repo.split("/", 1)
        
        # Start action
        step_id = await self.stream_action("find_related_prs", {
            "repo": repo,
            "query": query,
            "state": state,
            "limit": limit
        })
        
        try:
            # Fetch pull requests
            prs = self.github._fetch_pull_requests(owner, repo_name, limit=limit)
            
            # Filter by query if provided
            if query:
                filtered_prs = []
                query_lower = query.lower()
                for pr in prs:
                    if (query_lower in pr["title"].lower() or 
                        query_lower in pr.get("body", "").lower() or
                        any(query_lower in label["name"].lower() for label in pr.get("labels", []))):
                        filtered_prs.append(pr)
                prs = filtered_prs
            
            # Filter by state if specified
            if state != "all":
                prs = [pr for pr in prs if pr["state"] == state]
            
            await self.stream_thought(f"Found {len(prs)} related pull requests")
            
            # Build structured result
            result = {
                "repo": repo,
                "pull_requests": [
                    {
                        "number": pr["number"],
                        "title": pr["title"],
                        "state": pr["state"],
                        "author": pr["user"]["login"],
                        "created_at": pr["created_at"],
                        "merged": pr.get("merged", False),
                        "url": pr["html_url"]
                    }
                    for pr in prs
                ],
                "total_count": len(prs),
                "query": query,
                "state": state
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise

        # @register_function
        # @track_function
    async def get_file_content(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch the content of a file from a GitHub repository.
        
        Args:
            context: Dictionary containing:
                - repo (str): Repository in format 'owner/repo'
                - path (str): File path within the repository
                - ref (str, optional): Branch, tag, or commit SHA. Defaults to default branch.
        
        Returns:
            Dictionary with file content, size, SHA, and metadata.
        """
        """Fetch file content from repository."""
        await self.stream_thought("Fetching file content from repository...")
        
        # Extract parameters
        repo = context.get("repo")
        path = context.get("path")
        ref = context.get("ref")
        
        if not repo or not path:
            raise ValueError("Repository and path parameters are required")
        
        # Parse repo into owner and repo_name
        if "/" not in repo:
            raise ValueError("Repository must be in format 'owner/repo'")
        owner, repo_name = repo.split("/", 1)
        
        # Start action
        step_id = await self.stream_action("get_file_content", {
            "repo": repo,
            "path": path,
            "ref": ref
        })
        
        try:
            # Build API URL
            url = f"{self.base_url}/repos/{owner}/{repo_name}/contents/{path}"
            
            # Make request with ref parameter if provided
            params = {"ref": ref} if ref else {}
            response = self.github._make_request("GET", url, params=params)
            
            # Check encoding before decoding
            encoding = response.get("encoding")
            if encoding == "base64":
                content = base64.b64decode(response["content"]).decode("utf-8")
            else:
                # Handle non-base64 content (shouldn't happen with GitHub API, but be safe)
                content = response["content"] if isinstance(response["content"], str) else str(response["content"])
            
            # Get default branch if ref not provided
            actual_ref = ref
            if not actual_ref:
                # Fetch repo info to get default branch
                repo_url = f"{self.base_url}/repos/{owner}/{repo_name}"
                repo_info = self.github._make_request("GET", repo_url)
                actual_ref = repo_info.get("default_branch", "main")
            
            await self.stream_thought(f"Retrieved file {path} ({len(content)} characters)")
            
            # Build structured result
            result = {
                "repo": repo,
                "path": path,
                "ref": actual_ref,
                "content": content,
                "size": response["size"],
                "sha": response["sha"],
                "url": response["html_url"],
                "encoding": encoding
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise

        # @register_function
        # @track_function
    async def get_blame_info(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Get git blame information (commit history) for a specific file.
        
        Args:
            context: Dictionary containing:
                - repo (str): Repository in format 'owner/repo'
                - path (str): File path within the repository
                - ref (str, optional): Branch, tag, or commit SHA. Defaults to default branch.
        
        Returns:
            Dictionary with blame info (commits that modified the file), authors, and dates.
        """
        """Get git blame information for a file."""
        await self.stream_thought("Fetching git blame information...")
        
        # Extract parameters
        repo = context.get("repo")
        path = context.get("path")
        ref = context.get("ref")
        
        if not repo or not path:
            raise ValueError("Repository and path parameters are required")
        
        # Parse repo into owner and repo_name
        if "/" not in repo:
            raise ValueError("Repository must be in format 'owner/repo'")
        owner, repo_name = repo.split("/", 1)
        
        # Start action
        step_id = await self.stream_action("get_blame_info", {
            "repo": repo,
            "path": path,
            "ref": ref
        })
        
        try:
            # Build API URL for commits that modified this file
            url = f"{self.base_url}/repos/{owner}/{repo_name}/commits"
            
            # Set up parameters
            params = {"path": path, "per_page": 100}
            if ref:
                params["sha"] = ref
            
            # Fetch commits that modified this file
            commits = self.github._make_request("GET", url, params=params)
            
            await self.stream_thought(f"Found {len(commits)} commits that modified {path}")
            
            # Build structured result
            result = {
                "repo": repo,
                "path": path,
                "ref": ref or "default",
                "blame_info": [
                    {
                        "sha": commit["sha"],
                        "author": commit["commit"]["author"]["name"],
                        "author_email": commit["commit"]["author"]["email"],
                        "date": commit["commit"]["author"]["date"],
                        "message": commit["commit"]["message"],
                        "url": commit["html_url"]
                    }
                    for commit in commits
                ],
                "total_commits": len(commits),
                "last_modified_by": commits[0]["commit"]["author"]["name"] if commits else None,
                "last_modified_at": commits[0]["commit"]["author"]["date"] if commits else None
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise

    async def create_pr_simple(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a pull request with simple parameters (for orchestrator workflows).

        Args:
            context: Dictionary containing:
                - repo (str): Repository in format 'owner/repo'
                - title (str): PR title
                - body (str): PR description
                - head (str): Head branch name
                - base (str): Base branch name (defaults to 'main')

        Returns:
            Dictionary with PR details, URL, and creation status.
        """
        await self.stream_thought("Creating pull request...")
        
        # Extract and validate parameters
        repo = context.get("repo")
        title = context.get("title")
        body = context.get("body")
        head = context.get("head")
        base = context.get("base", "main")
        
        if not repo or not title or not head:
            raise ValueError("repo, title, and head are required")
        
        # Parse repo
        if "/" not in repo:
            raise ValueError("Repository must be in format 'owner/repo'")
        owner, repo_name = repo.split("/", 1)
        
        # Start action tracking
        step_id = await self.stream_action("create_pr_simple", {
            "repo": repo,
            "title": title,
            "head": head,
            "base": base
        })
        
        try:
            # Create PR via GitHub API
            pr_data = {
                "title": title,
                "body": body or "",
                "head": head,
                "base": base
            }
            
            response = self.github._make_request("POST", f"{self.base_url}/repos/{owner}/{repo_name}/pulls", json=pr_data)
            
            await self.stream_thought(f"✅ Pull request created: {response['html_url']}")
            
            result = {
                "pr_url": response["html_url"],
                "pr_number": response["number"],
                "title": response["title"],
                "state": response["state"]
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            error_msg = f"Failed to create pull request: {str(e)}"
            await self.stream_thought(error_msg)
            await self.fail_action(step_id, error_msg)
            raise
    
    async def create_pr(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a pull request with code changes generated by CodeGenerationAgent.

        Args:
            context: Dictionary containing:
                - repo (str): Repository in format 'owner/repo'
                - fix_strategy (dict): Fix strategy from AnalysisAgent
                - base_branch (str, optional): Base branch for PR. Defaults to 'main'.
                - title (str, optional): PR title. Auto-generated if not provided.
                - body (str, optional): PR description. Auto-generated if not provided.

        Returns:
            Dictionary with PR details, URL, and creation status.
        """
        await self.stream_thought("Preparing to create pull request...")
        
        # Step 1: Extract and Validate Parameters
        repo = context.get("repo")
        fix_strategy = context.get("fix_strategy")
        base_branch = context.get("base_branch", "main")
        title = context.get("title")
        body = context.get("body")
        
        if not repo or not fix_strategy:
            raise ValueError("repo and fix_strategy are required")
        
        # Guard fix_strategy name before CodeGenerationAgent call
        if "name" not in fix_strategy:
            fix_strategy["name"] = "Code fix"
        
        # Parse repo into owner and repo_name
        if "/" not in repo:
            raise ValueError("Repository must be in format 'owner/repo'")
        owner, repo_name = repo.split("/", 1)
        
        # Start action tracking
        step_id = await self.stream_action("create_pr", {
            "repo": repo,
            "fix_strategy": fix_strategy.get("name", "Code fix"),
            "base_branch": base_branch
        })
        
        try:
            # Step 2: Generate Code Fix via CodeGenerationAgent
            await self.stream_thought("Generating code fix...")
            
            # Get repository URL from GitHub API
            repo_info = self.github._make_request("GET", f"{self.base_url}/repos/{owner}/{repo_name}")
            repo_url = repo_info["clone_url"]
            
            # Instantiate CodeGenerationAgent
            code_gen = CodeGenerationAgent(self.execution_id, self.db, self.user_id)
            
            # Call code generation
            code_result = await code_gen.generate_fix({
                "action": "generate_fix",
                "fix_strategy": fix_strategy,
                "repo_url": repo_url,
                "repo_name": repo,
                "branch": base_branch
            })
            
            # Extract results
            diff = code_result["diff"]
            files_changed = code_result["files_changed"]
            commit_message = code_result["commit_message"]
            workspace_path = code_result["workspace_path"]
            
            await self.stream_thought(f"Code fix generated with {len(files_changed)} files changed")
            
            # Step 3: Create Approval Gate
            await self.stream_thought("Requesting approval for pull request...")
            
            # Build preview data
            preview_data = {
                "repo": repo,
                "base_branch": base_branch,
                "diff": diff,
                "files_changed": files_changed,
                "commit_message": commit_message,
                "pr_title": title or fix_strategy.get("name", "Code fix"),
                "pr_body": body or fix_strategy.get("description", "")
            }
            
            # Create approval gate
            gate = await create_approval_gate(
                self.execution_id,
                self.db,
                self.__class__.__name__,
                "pr_creation",
                preview_data
            )
            
            # Wait for approval
            approved = await wait_for_approval(gate.id, self.db, timeout=1800)
            
            if not approved:
                await self.stream_thought("Pull request creation rejected by user")
                await self.fail_action(step_id, "User rejected PR creation")
                return {"status": "rejected", "reason": "User rejected PR creation"}
            
            await self.stream_thought("Pull request approved, proceeding with creation...")
            
            # Step 4: Create Branch
            await self.stream_thought("Creating branch...")
            
            # Generate branch name
            branch_name = f"brydge/fix-{fix_strategy.get('name', 'code-fix').lower().replace(' ', '-')}-{uuid.uuid4().hex[:8]}"
            
            # Get base branch SHA
            base_ref = self.github._make_request("GET", f"{self.base_url}/repos/{owner}/{repo_name}/git/refs/heads/{base_branch}")
            base_sha = base_ref["object"]["sha"]
            
            # Create new branch
            self.github._make_request("POST", f"{self.base_url}/repos/{owner}/{repo_name}/git/refs", json={
                "ref": f"refs/heads/{branch_name}",
                "sha": base_sha
            })
            
            await self.stream_thought(f"Branch created: {branch_name}")
            
            # Step 5: Create Single Commit for All Changed Files
            await self.stream_thought("Committing changes...")
            
            # Get current tree SHA for the branch
            branch_ref = self.github._make_request("GET", f"{self.base_url}/repos/{owner}/{repo_name}/git/refs/heads/{branch_name}")
            current_commit_sha = branch_ref["object"]["sha"]
            current_commit = self.github._make_request("GET", f"{self.base_url}/repos/{owner}/{repo_name}/git/commits/{current_commit_sha}")
            current_tree_sha = current_commit["tree"]["sha"]
            
            # Get current tree to preserve existing files
            current_tree = self.github._make_request("GET", f"{self.base_url}/repos/{owner}/{repo_name}/git/trees/{current_tree_sha}?recursive=1")
            tree_items = {item["path"]: item for item in current_tree["tree"]}
            
            # Process changed files
            for file in files_changed:
                file_path = Path(workspace_path) / file
                
                if file_path.exists():
                    # File exists - create or update
                    # Read file contents as bytes to handle binary files
                    content_bytes = file_path.read_bytes()
                    
                    # Create blob
                    blob_data = {
                        "content": base64.b64encode(content_bytes).decode(),
                        "encoding": "base64"
                    }
                    blob = self.github._make_request("POST", f"{self.base_url}/repos/{owner}/{repo_name}/git/blobs", json=blob_data)
                    
                    # Update tree item
                    tree_items[file] = {
                        "path": file,
                        "mode": "100644",  # Regular file
                        "type": "blob",
                        "sha": blob["sha"]
                    }
                else:
                    # File was deleted - remove from tree
                    if file in tree_items:
                        del tree_items[file]
            
            # Create new tree
            tree_data = {
                "base_tree": current_tree_sha,
                "tree": list(tree_items.values())
            }
            new_tree = self.github._make_request("POST", f"{self.base_url}/repos/{owner}/{repo_name}/git/trees", json=tree_data)
            
            # Create new commit
            commit_data = {
                "message": commit_message,
                "tree": new_tree["sha"],
                "parents": [current_commit_sha]
            }
            new_commit = self.github._make_request("POST", f"{self.base_url}/repos/{owner}/{repo_name}/git/commits", json=commit_data)
            
            # Update branch reference
            ref_data = {
                "sha": new_commit["sha"]
            }
            self.github._make_request("PATCH", f"{self.base_url}/repos/{owner}/{repo_name}/git/refs/heads/{branch_name}", json=ref_data)
            
            await self.stream_thought(f"Committed {len(files_changed)} files in single commit")
            
            # Step 6: Create Pull Request
            await self.stream_thought("Creating pull request...")
            
            # Build PR title and body
            pr_title = title or fix_strategy.get("name", "Code fix")
            pr_body = body or f"""{fix_strategy.get('description', '')}

## Changes
{chr(10).join(f'- {f}' for f in files_changed)}

## Fix Strategy
{chr(10).join(f'{i+1}. {step}' for i, step in enumerate(fix_strategy.get('steps', [])))}

---
*Generated by Brydge AI Agent*
"""
            
            # Create PR
            pr = self.github._make_request("POST", f"{self.base_url}/repos/{owner}/{repo_name}/pulls", json={
                "title": pr_title,
                "body": pr_body,
                "head": branch_name,
                "base": base_branch
            })
            
            pr_number = pr["number"]
            pr_url = pr["html_url"]
            
            await self.stream_thought(f"Pull request created: #{pr_number}")
            
            # Step 7: Build Result
            result = {
                "status": "success",
                "pr_number": pr_number,
                "pr_url": pr_url,
                "branch_name": branch_name,
                "files_changed": files_changed,
                "commit_message": commit_message
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.stream_thought(f"Error creating pull request: {str(e)}")
            await self.fail_action(step_id, str(e))
            raise
    
    async def create_branch(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new branch in a GitHub repository.
        
        Args:
            context: Dictionary containing:
                - repository (str): Repository in format 'owner/repo'
                - branch_name (str): Name of the new branch
                - base_branch (str, optional): Base branch to create from. Defaults to 'main'.
        
        Returns:
            Dictionary with branch creation status and details.
        """
        repository = context.get("repository")
        branch_name = context.get("branch_name")
        base_branch = context.get("base_branch", "main")
        
        if not repository or not branch_name:
            raise ValueError("Repository and branch_name parameters are required")
        
        await self.stream_thought(f"Creating branch '{branch_name}' from '{base_branch}'...")
        step_id = await self.stream_action("create_branch", {
            "repository": repository,
            "branch_name": branch_name,
            "base_branch": base_branch
        })
        
        try:
            # Get the SHA of the base branch
            base_ref_url = f"{self.base_url}/repos/{repository}/git/ref/heads/{base_branch}"
            base_response = self.github._make_request("GET", base_ref_url)
            base_sha = base_response["object"]["sha"]
            
            # Create new branch
            create_ref_url = f"{self.base_url}/repos/{repository}/git/refs"
            create_data = {
                "ref": f"refs/heads/{branch_name}",
                "sha": base_sha
            }
            
            create_response = self.github._make_request("POST", create_ref_url, json=create_data)
            
            result = {
                "success": True,
                "branch_name": branch_name,
                "base_branch": base_branch,
                "sha": base_sha
            }
            
            await self.stream_thought(f"✅ Branch '{branch_name}' created successfully")
            await self.complete_action(step_id, result)
            return result
                
        except Exception as e:
            await self.stream_thought(f"Error creating branch: {str(e)}")
            await self.fail_action(step_id, str(e))
            raise
    
    async def commit_and_push(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Commit changes to a file and push to a branch.
        
        Args:
            context: Dictionary containing:
                - repository (str): Repository in format 'owner/repo'
                - branch (str): Branch to commit to
                - file_path (str): Path to the file to modify
                - content (str): New content of the file
                - message (str): Commit message
        
        Returns:
            Dictionary with commit details.
        """
        repository = context.get("repository")
        branch = context.get("branch")
        file_path = context.get("file_path")
        content = context.get("content")
        message = context.get("message")
        
        if not all([repository, branch, file_path, content, message]):
            raise ValueError("repository, branch, file_path, content, and message parameters are required")
        
        await self.stream_thought(f"Committing changes to {file_path} on branch {branch}...")
        step_id = await self.stream_action("commit_and_push", {
            "repository": repository,
            "branch": branch,
            "file_path": file_path,
            "message": message
        })
        
        try:
            # Get current file SHA (if it exists)
            file_url = f"{self.base_url}/repos/{repository}/contents/{file_path}"
            
            file_sha = None
            try:
                file_response = self.github._make_request("GET", file_url, params={"ref": branch})
                file_sha = file_response.get("sha")
            except:
                pass  # File doesn't exist yet, that's okay
            
            # Commit the file
            import base64
            content_bytes = content.encode('utf-8')
            encoded_content = base64.b64encode(content_bytes).decode('utf-8')
            
            commit_data = {
                "message": message,
                "content": encoded_content,
                "branch": branch
            }
            
            if file_sha:
                commit_data["sha"] = file_sha
            
            commit_url = f"{self.base_url}/repos/{repository}/contents/{file_path}"
            commit_response = self.github._make_request("PUT", commit_url, json=commit_data)
            
            result = {
                "success": True,
                "commit_sha": commit_response["commit"]["sha"],
                "file_path": file_path,
                "branch": branch,
                "message": message
            }
            
            await self.stream_thought(f"✅ Committed changes to {file_path}")
            await self.complete_action(step_id, result)
            return result
                
        except Exception as e:
            await self.stream_thought(f"Error committing changes: {str(e)}")
            await self.fail_action(step_id, str(e))
            raise
