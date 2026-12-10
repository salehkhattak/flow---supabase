# Agent Framework

## Overview

This is a multi-agent orchestration system for automating engineering workflows with human-in-the-loop approval gates. The framework enables complex task automation by coordinating multiple specialized agents while maintaining human oversight for critical decisions.

## Current Architecture (v1.0)

**Note**: The current implementation uses a **hybrid architecture** where only the OrchestratorAgent has LLM capabilities, while worker agents (GitHubAgent, SlackAgent) are specialized API clients. This is documented as the foundation for future evolution to full multi-agent LLM capabilities.

### Architecture Diagram

```
┌─────────────────────────────────────┐
│        OrchestratorAgent            │ ← LLM-powered (NVIDIA/OpenAI)
│  (Planning, Reasoning, Coordination)│
└─────────────────┬───────────────────┘
                  │
        ┌─────────┼─────────┐
        │         │         │
   ┌────▼───┐ ┌──▼───┐ ┌───▼────┐
   │GitHub  │ │Slack │ │Other   │ ← API Clients (No LLM)
   │Client  │ │Client│ │Clients │
   └────────┘ └──────┘ └────────┘
```

### Current Agent Types

1. **OrchestratorAgent**: The only LLM-powered agent
   - Uses global `llm_service` for planning and reasoning
   - Coordinates all workflow execution
   - Handles approval gates and decision making

2. **Worker Agents** (GitHubAgent, SlackAgent): Specialized API clients
   - **No LLM capabilities** - pure data fetching and processing
   - Stream thoughts and actions via WebSocket
   - Return structured data to orchestrator
   - **Future**: Will be enhanced with individual LLM capabilities

## Evolution Plan (v2.0)

The framework is designed to evolve into a true multi-agent system where each agent has its own LLM capabilities:

### Target Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  GitHubAgent    │    │  SlackAgent     │    │OrchestratorAgent│
│  (LLM-enabled)  │◄──►│  (LLM-enabled)  │◄──►│  (LLM-enabled)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
   GitHub API              Slack API              Coordination
```

### Planned Enhancements

1. **Individual Agent LLMs**: Each agent will have its own LLM instance
2. **Agent-to-Agent Communication**: Direct communication between agents
3. **Specialized Reasoning**: Each agent will have domain-specific reasoning
4. **Autonomous Decision Making**: Agents can make independent decisions
5. **Learning and Memory**: Agents can learn from interactions

### Evolution Roadmap

#### Phase 1: Current Implementation (v1.0) ✅
- **OrchestratorAgent**: LLM-powered coordinator
- **Worker Agents**: Specialized API clients (GitHub, Slack)
- **Centralized Reasoning**: All LLM operations in orchestrator
- **WebSocket Streaming**: Real-time visibility into operations

#### Phase 2: Enhanced Worker Agents (v2.0) 🚧
- **Individual LLMs**: Each agent gets its own LLM instance
- **Specialized Knowledge**: Domain-specific reasoning capabilities
- **Autonomous Operations**: Agents can make independent decisions
- **Agent Communication**: Direct agent-to-agent messaging

#### Phase 3: Full Multi-Agent System (v3.0) 🔮
- **Distributed Intelligence**: Agents work independently and collaboratively
- **Learning Systems**: Agents learn from interactions and improve
- **Dynamic Workflows**: Agents can create and modify workflows autonomously
- **Advanced Coordination**: Sophisticated multi-agent collaboration patterns

## LLM Configuration

### Current Setup (v1.0)
- **Global LLM Service**: Single `llm_service` instance shared across the application
- **Provider Selection**: Configured via `settings.LLM_PROVIDER` (nvidia/openai)
- **Orchestrator Only**: Only the OrchestratorAgent uses LLM capabilities
- **Worker Agents**: No LLM access - pure API clients

### Configuration
```python
# In app/services/llm.py
if settings.LLM_PROVIDER == "nvidia":
    self.client = AsyncOpenAI(
        api_key=settings.NVIDIA_API_KEY,
        base_url=settings.NVIDIA_BASE_URL,
    )
    self.model = settings.NVIDIA_MODEL
else:  # openai
    self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    self.model = settings.OPENAI_MODEL
```

### Future Setup (v2.0)
- **Per-Agent LLMs**: Each agent will have its own LLM instance
- **Specialized Models**: Different models for different agent types
- **Agent-Specific Configuration**: Custom prompts and parameters per agent

## Architecture

### BaseAgent Class

The `BaseAgent` abstract class provides the foundation for all agents in the system:

- **Abstract `execute()` method**: Each agent must implement this to perform its specific task
- **Streaming methods**: `stream_thought()` and `stream_action()` for real-time communication
- **State management**: Automatic database persistence and WebSocket streaming
- **Error handling**: Built-in methods for handling failures and errors

### OrchestratorAgent

The `OrchestratorAgent` manages the overall execution workflow:

- **Request Analysis**: Uses LLM to understand incoming requests
- **Plan Creation**: Generates structured execution plans with approval gates
- **Step Execution**: Coordinates agent execution with error handling and retries
- **Approval Management**: Handles human-in-the-loop approval workflows
- **State Tracking**: Maintains execution state in PostgreSQL

### Execution Flow

1. **Analyze**: Understand the request and identify requirements
2. **Plan**: Create a structured execution plan with steps and approval gates
3. **Execute**: Run each step sequentially with error handling
4. **Approve**: Wait for human approval when required
5. **Complete**: Mark execution as finished and return results

### Communication

- **WebSocket Streaming**: Real-time chain-of-thought communication
- **Database Persistence**: All state changes are immediately saved
- **Message Format**: Standardized JSON messages for different event types

### State Management

- **PostgreSQL**: Primary state storage for executions, steps, and approvals
- **Immediate Commits**: Each step is committed immediately for durability
- **Audit Trail**: Complete history of all agent actions and decisions

## Creating a New Agent

### Template

```python
from app.agents.base import BaseAgent
from typing import Dict, Any

class MyCustomAgent(BaseAgent):
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        # Stream your thinking process
        await self.stream_thought("Starting my custom task...")
        
        # Perform your action
        step_id = await self.stream_action("custom_action", {"param": "value"})
        
        try:
            # Do the actual work
            result = await self.do_actual_work(context)
            
            # Mark action as completed
            await self.complete_action(step_id, result)
            
            return {"status": "success", "result": result}
            
        except Exception as e:
            # Handle errors
            await self.fail_action(step_id, str(e))
            raise
```

**Reference Implementations:**
- **GitHubAgent & SlackAgent**: External API integration patterns
- **JiraAgent & ConfluenceAgent**: Database query patterns for mock data
- **WeaviateQueryAgent**: Service composition pattern for shared resources
- **AnalysisAgent**: Multi-phase LLM reasoning pattern for complex analysis
- **CodeGenerationAgent**: Claude Agent SDK integration with file operations and streaming

Choose the appropriate pattern based on your agent's purpose:
- **External API**: Follow GitHubAgent/SlackAgent with brydge wrapper
- **Database/Mock Data**: Follow JiraAgent/ConfluenceAgent with SQLAlchemy queries
- **Shared Services**: Follow WeaviateQueryAgent with service composition
- **Complex Reasoning**: Follow AnalysisAgent with multi-phase LLM calls
- **Code Generation**: Follow CodeGenerationAgent with Claude SDK integration

All agents follow identical structural patterns:
- Inherit from `BaseAgent`
- Implement `execute()` dispatcher
- Use `stream_thought()`, `stream_action()`, `complete_action()`, `fail_action()`
- Return structured data for orchestrator consumption
- Include docstrings for NAT decorator integration

Choose the appropriate pattern based on your data source:
- **External API**: Follow GitHubAgent/SlackAgent pattern with brydge wrapper
- **Database**: Follow JiraAgent/ConfluenceAgent pattern with SQLAlchemy queries

### Key Points

- Inherit from `BaseAgent`
- Implement the `execute()` method
- Use `stream_thought()` for chain-of-thought reasoning
- Use `stream_action()` for significant actions
- Handle errors gracefully with `fail_action()`
- Return structured results

### Database Query Pattern (Jira & Confluence Agents)

The Jira and Confluence agents demonstrate a pattern for working with data stored in the `documents` table. This is useful for:
- Development and testing purposes
- Working with structured data from external systems
- Offline development without external dependencies

**Key Techniques:**

1. **Query by Brydge ID**: Filter documents by `brydge_id` to isolate data for specific integration

2. **JSONB Filtering**: Use SQLAlchemy JSON operators to filter by `doc_metadata` fields:
   ```python
   # Filter by type
   query.filter(Document.doc_metadata['type'].astext == 'jira_ticket')
   
   # Filter by nested field
   query.filter(Document.doc_metadata['status'].astext == 'In Progress')
   
   # Filter by array contains
   query.filter(Document.doc_metadata['labels'].contains(['bug']))
   ```

3. **Text Search**: Use `ilike` for case-insensitive search:
   ```python
   query.filter(Document.title.ilike(f'%{search_term}%'))
   ```

4. **Structured Response**: Parse `doc_metadata` JSONB to extract structured fields:
   ```python
   result = {
       "ticket_id": doc.source_id,
       "status": doc.doc_metadata.get("status"),
       "priority": doc.doc_metadata.get("priority"),
       # ... other fields
   }
   ```

**Migration Path:**
When migrating from database queries to direct API integration:
1. Keep the same method signatures and return structures
2. Replace database queries with API calls via brydge
3. Update constructor to instantiate brydge class (like GitHubAgent)
4. No changes needed to orchestrator or MCP server

This pattern ensures seamless transition from database to API integration.

### Service Composition Pattern (Weaviate Agent)

The Weaviate agent demonstrates a different pattern from other agents - it composes existing services rather than wrapping a brydge:

**Key Differences:**

1. **No Brydge Required**: Weaviate is a shared resource, not user-specific
   ```python
   def __init__(self, execution_id: str, db: Session, user_id: int):
       super().__init__(execution_id, db, user_id)
       self.vector_store = get_vector_store()  # Shared instance
       self.embedding_service = embedding_service  # Global service
       self.llm_service = llm_service  # Global service
   ```

2. **Service Composition**: Combines multiple services for complex operations
   - `VectorStore` for semantic search
   - `EmbeddingService` for query vectorization
   - `LLMService` for RAG-based question answering

3. **Code Reuse**: Wraps existing methods instead of duplicating logic
   ```python
   # Reuse existing VectorStore methods
   results = await self.vector_store.hybrid_search(query, query_vector, limit, brydge_id)
   
   # Reuse existing EmbeddingService
   query_vector = await self.embedding_service.generate_embedding(query)
   
   # Reuse existing LLMService for RAG
   answer = await self.llm_service.generate_answer(question, results)
   ```

4. **Enhanced Features**: Adds value on top of existing infrastructure
   - **Confidence Scoring**: Converts Weaviate distance to interpretable confidence
   - **Source Grouping**: Groups results by source (github, jira, confluence, slack)
   - **Pagination**: Supports configurable limits (25, 50, 100 results)
   - **Hybrid Search**: Combines keyword + semantic search by default

**When to Use This Pattern:**
- Agent operates on shared resources (not user-specific)
- Agent combines multiple existing services
- Agent adds orchestration/enhancement layer over existing functionality
- No external API integration required

**Confidence Scoring Formula:**
```python
confidence = 1 / (1 + distance)
```
This converts Weaviate's distance metric (lower = better) to confidence score (higher = better) on a 0-1 scale.

**RAG Pattern:**
The `ask_question` method demonstrates the RAG (Retrieval Augmented Generation) pattern:
1. Generate embedding for question
2. Search vector store for relevant documents
3. Pass documents as context to LLM
4. Generate natural language answer with citations
5. Return answer with source documents and confidence scores
```

### Multi-Phase LLM Reasoning Pattern (Analysis Agent)

The Analysis agent demonstrates a sophisticated pattern for complex reasoning tasks that require multiple LLM calls with specialized prompts:

**Key Characteristics:**

1. **No External Data Sources**: Operates entirely on data passed from other agents
   ```python
   def __init__(self, execution_id: str, db: Session, user_id: int):
       super().__init__(execution_id, db, user_id)
       self.llm_service = llm_service  # Only dependency
       # No brydge, no vector store, no external APIs
   ```

2. **Multi-Phase Analysis**: Breaks complex reasoning into sequential phases
   - Phase 1: Root cause identification
   - Phase 2: Affected files/components analysis
   - Phase 3: Fix strategy generation
   - Phase 4: Confidence scoring
   - Phase 5: Actionable recommendations

3. **Specialized System Prompts**: Each LLM call uses a task-specific system prompt
   ```python
   # Root cause analysis
   await llm_service.generate_answer(
       query=analysis_prompt,
       system_prompt="You are an expert system analyst specializing in root cause analysis..."
   )
   
   # Confidence scoring
   await llm_service.generate_answer(
       query=confidence_prompt,
       system_prompt="You are an expert at evaluating evidence strength and risk assessment..."
   )
   ```

4. **Structured Output Parsing**: Requests JSON responses from LLM and parses them
   - Uses helper method `_extract_json_from_llm_response()` to handle markdown-wrapped JSON
   - Includes error handling with fallbacks for malformed responses
   - Validates structure before using parsed data

5. **Evidence-Based Confidence Scoring**: Generates confidence scores based on:
   - Strength of evidence from multiple sources
   - Completeness of available information
   - Alignment with best practices
   - Risk factors

6. **Cross-Source Synthesis**: Combines insights from multiple data sources
   - GitHub: Code changes, commits, PRs, blame info
   - Slack: Team conversations, context, discussions
   - Jira: Tickets, priorities, assignees, workflows
   - Confluence: Documentation, procedures, guidelines
   - Weaviate: Semantic search results, related issues

**When to Use This Pattern:**
- Agent performs complex reasoning requiring multiple perspectives
- Task benefits from breaking down into sequential analysis phases
- Output requires confidence scoring or risk assessment
- Agent synthesizes data from multiple sources
- No external API calls needed (operates on provided data)

**Streaming Strategy:**
Stream thoughts between each phase to provide real-time visibility:
```python
await self.stream_thought("Starting cross-source analysis...")
await self.stream_thought("Gathering context from all sources...")
await self.stream_thought("Analyzing patterns to identify root cause...")
await self.stream_thought("Root cause identified")
await self.stream_thought("Identifying affected files and components...")
await self.stream_thought(f"Identified {len(affected_files)} affected files")
await self.stream_thought("Generating fix strategies...")
await self.stream_thought(f"Generated {len(strategies)} fix strategies")
await self.stream_thought("Calculating confidence scores...")
await self.stream_thought("Confidence scoring complete")
await self.stream_thought("Generating actionable recommendations...")
```

**Error Handling:**
- Gracefully handle missing data sources (analyze with whatever is available)
- Parse JSON with fallbacks for malformed LLM responses
- Validate structure of parsed data before using
- Default confidence scores if parsing fails
- Wrap entire method in try-except with proper cleanup

**Integration with Orchestrator:**
The orchestrator calls this agent after gathering data from other agents:
```python
# Orchestrator execution flow
1. GitHubAgent.analyze_recent_commits() → github_data
2. SlackAgent.get_conversation_context() → slack_data
3. JiraAgent.fetch_ticket() → jira_data
4. ConfluenceAgent.search_docs() → confluence_data
5. WeaviateQueryAgent.semantic_search() → weaviate_data
6. AnalysisAgent.synthesize_context(all_data) → analysis_result
7. CodeGenerationAgent.generate_fix(analysis_result) → code_fix
```

### Claude Agent SDK Integration Pattern (Code Generation Agent)

The Code Generation agent demonstrates integration with Claude Agent SDK for autonomous code generation with file operations:

**Key Characteristics:**

1. **External SDK Integration**: Uses Claude Agent SDK instead of direct API calls
   ```python
   from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions
   
   options = ClaudeAgentOptions(
       cwd=workspace_dir,  # Repository workspace
       allowed_tools=["Read", "Write", "Edit", "Bash"],
       permission_mode="acceptEdits"
   )
   
   async with ClaudeSDKClient(options=options) as client:
       await client.query(instructions)
       async for message in client.receive_messages():
           # Handle streaming content blocks
   ```

2. **Repository Operations**: Clones repositories and manages workspace
   - Uses subprocess for git operations (clone, diff)
   - Creates temporary workspace per execution
   - Cleans up after completion (optional)

3. **Streaming Bridge**: Maps Claude's content blocks to WebSocket messages
   - `ThinkingBlock` → `stream_thought("[Claude thinking] ...")`
   - `ToolUseBlock` → `stream_thought("[Tool: Read] ...")`
   - `ToolResultBlock` → `stream_thought("[Tool error] ...")` (if error)
   - `TextBlock` → `stream_thought("[Claude] ...")`

4. **Comprehensive Error Handling**: Handles SDK, CLI, and subprocess errors
   - `RateLimitError`: Respect retry-after header, wait and retry
   - `PermissionDeniedError`: Check API key and permissions
   - `APITimeoutError`: Increase timeout or reduce workload
   - `CLINotFoundError`: Install Claude CLI via npm
   - `ProcessError`: Check CLI logs and configuration
   - `subprocess` errors: Handle git clone/diff failures

5. **File Operations via Claude**: Claude SDK handles all file modifications
   - Read: Examine existing code
   - Write: Create new files
   - Edit: Modify existing files
   - Bash: Run commands (tests, linters, etc.)
   - No manual file manipulation needed

6. **Diff Generation**: Uses git to capture changes
   ```python
   # After Claude makes changes
   diff = subprocess.run(["git", "diff"], cwd=workspace_dir, capture_output=True)
   files_changed = parse_diff_headers(diff.stdout)
   ```

**When to Use This Pattern:**
- Agent needs to generate or modify code autonomously
- Task requires file system operations (read, write, edit)
- Need to capture changes as diffs for approval gates
- Want to leverage Claude's coding capabilities with tool use
- Repository context is important for code generation

**Prerequisites:**
- Claude Code CLI installed: `npm install -g @anthropic-ai/claude-code`
- Anthropic API key configured in settings
- Git installed for repository operations
- Sufficient disk space for temporary workspaces

**Error Recovery:**
- Rate limits: Exponential backoff with retry-after header
- Permission errors: Validate API key and model access
- CLI errors: Check CLI installation and PATH
- Git errors: Validate repository URL and credentials
- Timeout errors: Increase timeout or simplify task

**Integration with Orchestrator:**
The orchestrator calls this agent after analysis:
```python
# Orchestrator execution flow
1. AnalysisAgent.synthesize_context(all_data) → analysis_result
2. CodeGenerationAgent.generate_fix(analysis_result) → code_fix
3. [Approval Gate] Show diff to user
4. GitHubAgent.create_pr(code_fix) → pr_created
5. SlackAgent.notify_manager(pr_link) → notification_sent
```

**Session Management:**
The agent returns a session object for potential future use:
- Resume interrupted sessions
- Track token usage and costs
- Audit tool usage and file operations
- Debug issues with specific executions

## Implemented Agents

### GitHubAgent

The `GitHubAgent` provides read operations for GitHub repositories, leveraging the existing `GitHubBrydge` for API interactions.

**Available Operations:**

1. **analyze_recent_commits**: Fetches and analyzes recent commits from a repository
   - Context parameters: `repo` (owner/repo), `since` (optional, e.g., "7 days ago"), `limit` (optional, default 20)
   - Returns: List of commits with SHA, message, author, date, and URL

2. **find_related_prs**: Searches for pull requests matching criteria
   - Context parameters: `repo` (owner/repo), `query` (optional search term), `state` (optional: open/closed/all), `limit` (optional, default 50)
   - Returns: List of PRs with number, title, state, author, dates, and merge status

3. **get_file_content**: Retrieves the content of a specific file
   - Context parameters: `repo` (owner/repo), `path` (file path), `ref` (optional branch/commit)
   - Returns: File content, size, SHA, and metadata

4. **get_blame_info**: Gets commit history for a specific file (git blame)
   - Context parameters: `repo` (owner/repo), `path` (file path), `ref` (optional)
   - Returns: List of commits that modified the file with author, date, and message

**Usage Example:**

```python
from app.agents import GitHubAgent

# Instantiate the agent
agent = GitHubAgent(execution_id="exec-123", db=db_session, user_id=1)

# Execute an operation
result = await agent.execute({
    "action": "analyze_recent_commits",
    "repo": "facebook/react",
    "since": "7 days ago",
    "limit": 10
})
```

**Implementation Notes:**
- Composes a `GitHubBrydge` instance internally for API calls
- Queries the user's GitHub brydge from the database to get OAuth credentials
- All operations include chain-of-thought streaming via `stream_thought()` and `stream_action()`
- Returns structured data optimized for orchestrator consumption
- Implements proper error handling with `fail_action()` on exceptions

This provides a reference for other engineers implementing similar agents (Slack, Jira, Confluence, etc.).

## NAT Integration (Migration in Progress)

### Overview

We're migrating from a custom agent framework to **NVIDIA NeMo Agent Toolkit (NAT)** for better maintainability, observability, and API exposure via Model Context Protocol (MCP).

### Hybrid Architecture

During migration, we use a **brydge pattern** that combines:
- **NAT's Agent class**: Provides decorators, profiling, and MCP support
- **Custom BaseAgent**: Handles database persistence and WebSocket streaming

```python
from app.agents.nat_bridge import NATBridgeAgent
from nvidia_nat import register_function, track_function

class MyAgent(NATBridgeAgent):
    def __init__(self, execution_id: str, db: Session, user_id: int):
        super().__init__(execution_id, db, user_id, name="MyAgent")
    
    @register_function  # NAT decorator: registers as tool
    @track_function     # NAT decorator: adds profiling
    async def my_method(self, context: dict) -> dict:
        """Method docstring becomes tool description for LLM."""
        await self.stream_thought("Doing something...")  # Custom streaming
        # Your logic here
        return {"result": "success"}
```

### NAT Decorators

**`@register_function`**:
- Registers the method as an agent tool
- Makes it discoverable by orchestrator and MCP clients
- Uses docstring as tool description
- Extracts parameter types from function signature

**`@track_function`**:
- Adds automatic profiling (latency, token usage, costs)
- Captures SPAN_START/CHUNK/END events
- Provides observability for debugging and optimization
- Exports metrics for analysis

### MCP Server

Agents are automatically exposed via MCP protocol at `/api/mcp`:

```bash
# Initialize MCP server
curl -X POST https://your-backend.com/api/mcp/init \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# List available tools
curl https://your-backend.com/api/mcp/tools \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Execute a tool
curl -X POST https://your-backend.com/api/mcp/tools/github_analyze_commits/execute \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"repo": "facebook/react", "limit": 10}'
```

### Benefits of NAT Integration

1. **Maintainability**: Decorators make intent clear, less boilerplate
2. **Observability**: Built-in profiling and telemetry
3. **Reusability**: Methods become reusable tools across agents
4. **API Exposure**: MCP server enables external client access (Claude, Cursor, etc.)
5. **Cost Tracking**: Automatic token usage and cost calculation
6. **Interoperability**: Standard MCP protocol for tool sharing

### Migration Checklist

When creating a new agent:
- ✅ Inherit from `NATBridgeAgent` instead of `BaseAgent`
- ✅ Add `@register_function` to all public methods
- ✅ Add `@track_function` for profiling
- ✅ Write detailed docstrings (used by LLM for tool selection)
- ✅ Keep using `stream_thought()` and `stream_action()` for real-time updates
- ✅ Register agent in MCP server (`backend/app/api/mcp_server.py`)

### Examples: Reference Implementations

**GitHubAgent** (`backend/app/agents/github_agent.py`):
- 4 registered functions (analyze_commits, find_prs, get_file, blame)
- External API integration via GitHubBrydge
- Demonstrates API wrapper pattern with authentication
- Profiling on all methods

**SlackAgent** (`backend/app/agents/slack_agent.py`):
- 3 registered functions (get_conversation_context, search_messages, get_user_info)
- External API integration via SlackBrydge
- Demonstrates conversation-based API pattern
- Thread and channel message retrieval

**JiraAgent** (`backend/app/agents/jira_agent.py`):
- 3 registered functions (fetch_ticket, get_related_tickets, get_assignee_history)
- Database integration querying documents table
- Demonstrates database query pattern for structured data
- Uses SQLAlchemy JSON operators for JSONB filtering
- Will be enhanced with direct Jira API integration in future

**ConfluenceAgent** (`backend/app/agents/confluence_agent.py`):
- 2 registered functions (search_docs, get_page_content)
- Database integration querying documents table
- Demonstrates documentation search pattern
- Content excerpt handling for search results
- Will be enhanced with direct Confluence API integration in future

**WeaviateQueryAgent** (`backend/app/agents/weaviate_agent.py`):
- 2 registered functions (semantic_search, ask_question)
- Wraps existing VectorStore and EmbeddingService infrastructure
- Demonstrates service composition pattern (no brydge required)
- Implements pagination, confidence scoring, and source grouping
- RAG pattern for natural language question answering
- Shared resource across all users (no user-specific credentials)

**AnalysisAgent** (`backend/app/agents/analysis_agent.py`):
- 1 registered function (synthesize_context)
- Cross-references data from multiple agents (GitHub, Slack, Jira, Confluence, Weaviate)
- Uses NVIDIA Nemotron for deep reasoning and root cause analysis
- Generates fix strategies with evidence-based confidence scoring
- Demonstrates multi-phase LLM reasoning pattern
- No brydge required (operates on data from other agents)
- Returns structured analysis with actionable recommendations

**CodeGenerationAgent** (`backend/app/agents/code_gen_agent.py`):
- 1 registered function (generate_fix)
- Integrates Claude Agent SDK for autonomous code generation
- Clones repositories, applies fixes using Claude's file operation tools
- Streams Claude's thinking, tool usage, and results via WebSocket
- Generates diffs and commit messages
- Comprehensive error handling for SDK, CLI, and subprocess errors
- No brydge required (operates on analysis data and repository URLs)

### Future: Full NAT Migration

Once all agents are migrated, we can:
1. Remove custom `BaseAgent` class
2. Use NAT's native streaming instead of WebSocket
3. Leverage NAT's built-in orchestration
4. Export profiling data to observability platforms

For now, the hybrid approach ensures backward compatibility while gaining NAT benefits incrementally.

## Execution Plan Format

Execution plans are stored as JSON in the database with this structure:

```json
{
  "steps": [
    {
      "step_number": 1,
      "agent_name": "GitHubAgent",
      "action": "analyze_recent_commits",
      "inputs": {
        "repo": "owner/repo",
        "since": "7 days ago"
      },
      "requires_approval": false
    },
    {
      "step_number": 2,
      "agent_name": "SlackAgent",
      "action": "send_notification",
      "inputs": {
        "channel": "#dev",
        "message": "Analysis complete"
      },
      "requires_approval": true
    }
  ]
}
```

### Field Descriptions

- **step_number**: Sequential order of execution
- **agent_name**: Class name of the agent to execute
- **action**: Specific action/method to call
- **inputs**: Parameters to pass to the agent
- **requires_approval**: Whether human approval is needed

## Approval Gates

### When to Use

Approval gates are created for:
- Code changes and deployments
- External communications (Slack, email)
- Data modifications
- Security-sensitive operations
- Any action requiring human oversight

### Approval Flow

1. **Gate Creation**: Orchestrator creates `ApprovalGate` record
2. **Frontend Notification**: WebSocket streams approval request
3. **User Decision**: Frontend displays approval UI
4. **Status Update**: User approves/rejects via API
5. **Execution Continuation**: Orchestrator polls for decision
6. **Result Handling**: Continue execution or abort based on decision

### Approval Gate Types

- **code_change**: Code modifications, refactoring
- **pr_creation**: Pull request creation and management
- **doc_update**: Documentation changes
- **notification**: External communications
- **slack_message**: Slack channel messages
- **deployment**: Production deployments

## Error Handling

### Retry Strategies

- **retry**: For transient errors (network, timeouts)
- **abort**: For fatal errors (authentication, validation)
- **skip**: For non-critical errors that can be bypassed

### Error Flow

1. **Error Detection**: Exception caught during step execution
2. **Error Logging**: Error saved as `AgentStep` with type "error"
3. **Strategy Selection**: Determine retry/abort/skip based on error type
4. **Recovery Action**: Execute chosen strategy
5. **State Update**: Update execution status if needed

### Error Types

- **Network Errors**: Connection timeouts, API failures → retry
- **Authentication Errors**: Invalid credentials, expired tokens → abort
- **Validation Errors**: Invalid input data, format issues → skip
- **System Errors**: Unexpected exceptions → abort

## WebSocket Message Format

### Message Types

#### Thought Messages
```json
{
  "type": "thought",
  "agent_name": "OrchestratorAgent",
  "content": "Analyzing request...",
  "step_id": "uuid-here",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

#### Action Messages
```json
{
  "type": "action",
  "agent_name": "GitHubAgent",
  "action": "create_pull_request",
  "details": {
    "repo": "owner/repo",
    "title": "Fix authentication bug"
  },
  "step_id": "uuid-here",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

#### Approval Required Messages
```json
{
  "type": "approval_required",
  "gate_id": "uuid-here",
  "gate_type": "pr_creation",
  "preview_data": {
    "title": "Fix authentication bug",
    "description": "Resolves issue #123"
  },
  "step_id": "uuid-here",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

#### Status Messages
```json
{
  "type": "status",
  "status": "executing",
  "message": "Starting plan execution",
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

#### Error Messages
```json
{
  "type": "error",
  "error": "Failed to connect to GitHub API",
  "details": {
    "step_id": "uuid-here",
    "retry_count": 2
  },
  "timestamp": "2024-01-15T10:30:00.000Z"
}
```

### Frontend Handling

The frontend should handle each message type appropriately:

- **thought**: Display in chat-like interface
- **action**: Show action progress with details
- **approval_required**: Display approval UI with preview
- **status**: Update execution status indicator
- **error**: Show error message with retry options

## Database Schema

### AgentExecution

Primary execution record containing:
- **id**: Unique execution identifier
- **user_id**: Owner of the execution
- **trigger_source**: How execution was initiated
- **trigger_data**: Context data from trigger
- **status**: Current execution state
- **execution_plan**: JSON plan structure
- **completed_at**: Completion timestamp

### AgentStep

Individual step records containing:
- **id**: Unique step identifier
- **execution_id**: Parent execution reference
- **agent_name**: Agent that performed the step
- **step_type**: Type of step (thought, action, approval, error)
- **content**: Step data and results
- **status**: Step completion status

### ApprovalGate

Approval gate records containing:
- **id**: Unique gate identifier
- **step_id**: Associated step reference
- **gate_type**: Type of approval required
- **preview_data**: Data for approval UI
- **status**: Approval status (pending, approved, rejected)
- **approved_by**: User who made the decision

## Future Enhancements

### Enhanced LLM Integration

The current implementation uses `LLMService` with Nemotron via the OpenAI-compatible API for:
- Request analysis and understanding
- Execution plan generation
- Chain-of-thought reasoning
- Structured JSON output parsing

Consider future enhancements for:
- Advanced agent orchestration patterns
- Built-in conversation management
- Enhanced reasoning capabilities
- Production-grade scalability

### Parallel Execution

Implement parallel execution for:
- Independent steps that don't share dependencies
- Concurrent API calls to different services
- Batch processing of similar operations

### Redis Pub/Sub for Approvals

Replace database polling with:
- Redis pub/sub for real-time approval notifications
- Reduced database load
- Faster approval response times
- Better scalability

### NVIDIA NeMo Agent Toolkit Integration

Consider integrating NVIDIA NeMo Agent Toolkit for:
- Advanced agent orchestration
- Built-in conversation management
- Enhanced reasoning capabilities
- Production-grade scalability

### Agent Metrics

Add performance tracking for:
- Execution time per agent
- Success/failure rates
- Resource utilization
- User satisfaction metrics

### Advanced Error Recovery

Implement sophisticated error handling:
- Automatic retry with exponential backoff
- Circuit breaker patterns
- Fallback agent strategies
- Error correlation and analysis
