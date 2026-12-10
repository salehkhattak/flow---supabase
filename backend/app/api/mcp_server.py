from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from nat.mcp import MCPServer
from app.agents.github_agent import GitHubAgent
from app.agents.slack_agent import SlackAgent
from app.agents.jira_agent import JiraAgent
from app.agents.confluence_agent import ConfluenceAgent
from app.agents.weaviate_agent import WeaviateQueryAgent
from app.agents.analysis_agent import AnalysisAgent
from app.agents.code_gen_agent import CodeGenerationAgent
from app.config import settings
import uuid

router = APIRouter()
mcp_server = MCPServer(name="Brydge Agent Server", version="1.0.0")


@router.post("/mcp/init")
async def initialize_mcp_server(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Initialize MCP server with user's agents."""
    
    # Register GitHub agent tools as factory functions
    try:
        # Register each method as an MCP tool factory
        mcp_server.register_tool(
            name="github_analyze_commits",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_github_agent(
                "analyze_recent_commits", args, db, user_id
            ),
            description="Analyze recent commits from a GitHub repository"
        )
        
        mcp_server.register_tool(
            name="github_find_prs",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_github_agent(
                "find_related_prs", args, db, user_id
            ),
            description="Search for pull requests in a GitHub repository"
        )
        
        mcp_server.register_tool(
            name="github_get_file",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_github_agent(
                "get_file_content", args, db, user_id
            ),
            description="Get the content of a file from a GitHub repository"
        )
        
        mcp_server.register_tool(
            name="github_blame",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_github_agent(
                "get_blame_info", args, db, user_id
            ),
            description="Get git blame information for a file"
        )
        
        # Register Slack agent tools as factory functions
        mcp_server.register_tool(
            name="slack_get_conversation",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_slack_agent(
                "get_conversation_context", args, db, user_id
            ),
            description="Get conversation context including messages from a Slack channel or thread"
        )
        
        mcp_server.register_tool(
            name="slack_search_messages",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_slack_agent(
                "search_messages", args, db, user_id
            ),
            description="Search for messages across all Slack conversations"
        )
        
        mcp_server.register_tool(
            name="slack_get_user",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_slack_agent(
                "get_user_info", args, db, user_id
            ),
            description="Get information about a Slack user"
        )
        
        # Register Jira agent tools
        mcp_server.register_tool(
            name="jira_fetch_ticket",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_jira_agent(
                "fetch_ticket", args, db, user_id
            ),
            description="Fetch a specific Jira ticket by ID with full details"
        )
        
        mcp_server.register_tool(
            name="jira_get_related_tickets",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_jira_agent(
                "get_related_tickets", args, db, user_id
            ),
            description="Search for related Jira tickets based on filters (status, assignee, priority, labels)"
        )
        
        mcp_server.register_tool(
            name="jira_get_assignee_history",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_jira_agent(
                "get_assignee_history", args, db, user_id
            ),
            description="Get all tickets assigned to a specific user with summary statistics"
        )
        
        # Register Confluence agent tools
        mcp_server.register_tool(
            name="confluence_search_docs",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_confluence_agent(
                "search_docs", args, db, user_id
            ),
            description="Search for Confluence pages based on query and filters (space, author, labels)"
        )
        
        mcp_server.register_tool(
            name="confluence_get_page",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_confluence_agent(
                "get_page_content", args, db, user_id
            ),
            description="Get the full content of a specific Confluence page"
        )
        
        # Register Weaviate agent tools (no brydge required - shared resource)
        mcp_server.register_tool(
            name="weaviate_semantic_search",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_weaviate_agent(
                "semantic_search", args, db, user_id
            ),
            description="Perform semantic search across all indexed documents with confidence scoring and source grouping"
        )
        
        mcp_server.register_tool(
            name="weaviate_ask_question",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_weaviate_agent(
                "ask_question", args, db, user_id
            ),
            description="Answer a question using RAG (Retrieval Augmented Generation) with relevant documents from knowledge base"
        )
        
        # Register Analysis agent tool (no brydge required - operates on data from other agents)
        mcp_server.register_tool(
            name="analysis_synthesize_context",
            function=lambda args, db=db, user_id=user.id: _create_and_execute_analysis_agent(
                "synthesize_context", args, db, user_id
            ),
            description="Synthesize context from multiple data sources (GitHub, Slack, Jira, Confluence, Weaviate) to identify root causes and generate fix strategies with confidence scores"
        )
        
        # Register Code Generation agent tool (no brydge required)
        try:
            mcp_server.register_tool(
                name="codegen_generate_fix",
                function=lambda args, db=db, user_id=user.id: _create_and_execute_code_gen_agent(
                    "generate_fix", args, db, user_id
                ),
                description="Generate code fixes using Claude Agent SDK with file operations, streaming progress, and diff generation"
            )
        except Exception as e:
            # Code generation agent doesn't require brydge, but may fail for other reasons (missing API key, CLI)
            print(f"Skipping Code Generation agent registration: {e}")
        
        return {
            "status": "initialized",
            "tools": mcp_server.list_tools(),
            "server_info": {
                "name": "Brydge Agent Server",
                "version": "1.0.0",
                "capabilities": ["tools", "prompts", "resources"]
            }
        }
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


async def _create_and_execute_github_agent(method_name: str, args: dict, db: Session, user_id: int):
    """Create a fresh GitHubAgent and execute the specified method."""
    execution_id = str(uuid.uuid4())
    agent = GitHubAgent(execution_id, db, user_id)
    
    # Map method names to actual methods
    method_map = {
        "analyze_recent_commits": agent.analyze_recent_commits,
        "find_related_prs": agent.find_related_prs,
        "get_file_content": agent.get_file_content,
        "get_blame_info": agent.get_blame_info
    }
    
    method = method_map.get(method_name)
    if not method:
        raise ValueError(f"Unknown method: {method_name}")
    
    return await method(args)


async def _create_and_execute_slack_agent(method_name: str, args: dict, db: Session, user_id: int):
    """Create a fresh SlackAgent and execute the specified method."""
    execution_id = str(uuid.uuid4())
    agent = SlackAgent(execution_id, db, user_id)
    
    # Map method names to actual methods
    method_map = {
        "get_conversation_context": agent.get_conversation_context,
        "search_messages": agent.search_messages,
        "get_user_info": agent.get_user_info
    }
    
    method = method_map.get(method_name)
    if not method:
        raise ValueError(f"Unknown method: {method_name}")
    
    return await method(args)


async def _create_and_execute_jira_agent(method_name: str, args: dict, db: Session, user_id: int):
    """Create a fresh JiraAgent and execute the specified method."""
    execution_id = str(uuid.uuid4())
    agent = JiraAgent(execution_id, db, user_id)
    
    # Map method names to actual methods
    method_map = {
        "fetch_ticket": agent.fetch_ticket,
        "get_related_tickets": agent.get_related_tickets,
        "get_assignee_history": agent.get_assignee_history
    }
    
    method = method_map.get(method_name)
    if not method:
        raise ValueError(f"Unknown method: {method_name}")
    
    return await method(args)


async def _create_and_execute_confluence_agent(method_name: str, args: dict, db: Session, user_id: int):
    """Create a fresh ConfluenceAgent and execute the specified method."""
    execution_id = str(uuid.uuid4())
    agent = ConfluenceAgent(execution_id, db, user_id)
    
    # Map method names to actual methods
    method_map = {
        "search_docs": agent.search_docs,
        "get_page_content": agent.get_page_content
    }
    
    method = method_map.get(method_name)
    if not method:
        raise ValueError(f"Unknown method: {method_name}")
    
    return await method(args)


async def _create_and_execute_weaviate_agent(method_name: str, args: dict, db: Session, user_id: int):
    """Create a fresh WeaviateQueryAgent and execute the specified method."""
    execution_id = str(uuid.uuid4())
    agent = WeaviateQueryAgent(execution_id, db, user_id)
    
    # Map method names to actual methods
    method_map = {
        "semantic_search": agent.semantic_search,
        "ask_question": agent.ask_question
    }
    
    method = method_map.get(method_name)
    if not method:
        raise ValueError(f"Unknown method: {method_name}")
    
    return await method(args)


async def _create_and_execute_analysis_agent(method_name: str, args: dict, db: Session, user_id: int):
    """Create a fresh AnalysisAgent and execute the specified method."""
    execution_id = str(uuid.uuid4())
    agent = AnalysisAgent(execution_id, db, user_id)
    
    # Map method names to actual methods
    method_map = {
        "synthesize_context": agent.synthesize_context
    }
    
    method = method_map.get(method_name)
    if not method:
        raise ValueError(f"Unknown method: {method_name}")
    
    return await method(args)


async def _create_and_execute_code_gen_agent(method_name: str, args: dict, db: Session, user_id: int):
    """Create a fresh CodeGenerationAgent and execute the specified method."""
    execution_id = str(uuid.uuid4())
    agent = CodeGenerationAgent(execution_id, db, user_id)
    
    # Map method names to actual methods
    method_map = {
        "generate_fix": agent.generate_fix
    }
    
    method = method_map.get(method_name)
    if not method:
        raise ValueError(f"Unknown method: {method_name}")
    
    return await method(args)


@router.get("/mcp/tools")
async def list_mcp_tools(user: User = Depends(get_current_user)):
    """List all available MCP tools."""
    return {
        "tools": mcp_server.list_tools()
    }


@router.post("/mcp/tools/{tool_name}/execute")
async def execute_mcp_tool(
    tool_name: str,
    arguments: dict,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Execute an MCP tool by name."""
    try:
        execution_id = str(uuid.uuid4())
        
        # Route to appropriate agent based on tool name prefix
        if tool_name.startswith("github_"):
            # Map tool names to method names
            method_map = {
                "github_analyze_commits": "analyze_recent_commits",
                "github_find_prs": "find_related_prs", 
                "github_get_file": "get_file_content",
                "github_blame": "get_blame_info"
            }
            method_name = method_map.get(tool_name)
            if not method_name:
                raise HTTPException(status_code=404, detail=f"Tool not found: {tool_name}")
            result = await _create_and_execute_github_agent(method_name, arguments, db, user.id)
        elif tool_name.startswith("slack_"):
            # Map tool names to method names
            method_map = {
                "slack_get_conversation": "get_conversation_context",
                "slack_search_messages": "search_messages",
                "slack_get_user": "get_user_info"
            }
            method_name = method_map.get(tool_name)
            if not method_name:
                raise HTTPException(status_code=404, detail=f"Tool not found: {tool_name}")
            result = await _create_and_execute_slack_agent(method_name, arguments, db, user.id)
        elif tool_name.startswith("jira_"):
            # Map tool names to method names
            method_map = {
                "jira_fetch_ticket": "fetch_ticket",
                "jira_get_related_tickets": "get_related_tickets",
                "jira_get_assignee_history": "get_assignee_history"
            }
            method_name = method_map.get(tool_name)
            if not method_name:
                raise HTTPException(status_code=404, detail=f"Tool not found: {tool_name}")
            result = await _create_and_execute_jira_agent(method_name, arguments, db, user.id)
        elif tool_name.startswith("confluence_"):
            # Map tool names to method names
            method_map = {
                "confluence_search_docs": "search_docs",
                "confluence_get_page": "get_page_content"
            }
            method_name = method_map.get(tool_name)
            if not method_name:
                raise HTTPException(status_code=404, detail=f"Tool not found: {tool_name}")
            result = await _create_and_execute_confluence_agent(method_name, arguments, db, user.id)
        elif tool_name.startswith("weaviate_"):
            # Map tool names to method names
            method_map = {
                "weaviate_semantic_search": "semantic_search",
                "weaviate_ask_question": "ask_question"
            }
            method_name = method_map.get(tool_name)
            if not method_name:
                raise HTTPException(status_code=404, detail=f"Tool not found: {tool_name}")
            result = await _create_and_execute_weaviate_agent(method_name, arguments, db, user.id)
        elif tool_name.startswith("analysis_"):
            # Map tool names to method names
            method_map = {
                "analysis_synthesize_context": "synthesize_context"
            }
            method_name = method_map.get(tool_name)
            if not method_name:
                raise HTTPException(status_code=404, detail=f"Tool not found: {tool_name}")
            result = await _create_and_execute_analysis_agent(method_name, arguments, db, user.id)
        elif tool_name.startswith("codegen_"):
            # Map tool names to method names
            method_map = {
                "codegen_generate_fix": "generate_fix"
            }
            method_name = method_map.get(tool_name)
            if not method_name:
                raise HTTPException(status_code=404, detail=f"Tool not found: {tool_name}")
            result = await _create_and_execute_code_gen_agent(method_name, arguments, db, user.id)
        else:
            raise HTTPException(status_code=404, detail=f"Tool not found: {tool_name}")
        
        return {
            "tool": tool_name,
            "result": result,
            "status": "success"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/mcp/health")
async def mcp_health_check():
    """Check MCP server health."""
    return {
        "status": "healthy",
        "server": "Brydge MCP Server",
        "version": "1.0.0",
        "tools_registered": len(mcp_server.list_tools())
    }
