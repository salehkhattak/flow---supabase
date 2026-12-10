# Brydge Backend

AI Knowledge Orchestration Platform - Backend Services

## Overview

The Brydge backend provides a multi-agent orchestration system for automating engineering workflows with human-in-the-loop approval gates. The system coordinates multiple specialized agents while maintaining human oversight for critical decisions.

## Quick Start

### Prerequisites

- Python 3.12+
- PostgreSQL 14+
- Redis 6+
- Node.js 18+ (for Claude CLI)
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd brydge/backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Set up database**
   ```bash
   alembic upgrade head
   python -m app.db.seed_demo_data
   ```

6. **Start the application**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## Code Generation Agent Setup

The Code Generation Agent uses Claude Agent SDK for autonomous code generation. Additional setup is required:

### Prerequisites

1. **Install Claude Code CLI**:
   ```bash
   npm install -g @anthropic-ai/claude-code
   ```

2. **Get Anthropic API Key**:
   - Sign up at https://console.anthropic.com/
   - Create an API key
   - Add to `.env` file:
     ```bash
     ANTHROPIC_API_KEY=your_api_key_here
     ```

3. **Verify Installation**:
   ```bash
   claude --version
   ```

### Configuration

The agent uses these settings from `config.py`:
- `ANTHROPIC_API_KEY`: Your Anthropic API key
- `ANTHROPIC_MODEL`: Claude model (default: claude-3-5-sonnet-20241022)
- `CLAUDE_CLI_PATH`: Path to Claude CLI (default: assumes in PATH)

### Usage

The Code Generation Agent:
1. Clones repositories to temporary workspaces
2. Uses Claude SDK to generate code fixes
3. Streams progress via WebSocket (thinking, tool usage, results)
4. Generates diffs and commit messages
5. Returns structured results for approval gates

### Troubleshooting

**Error: CLINotFoundError**
- Install Claude CLI: `npm install -g @anthropic-ai/claude-code`
- Verify it's in PATH: `which claude`

**Error: PermissionDeniedError**
- Check API key is valid
- Verify model access in Anthropic console

**Error: Git clone failed**
- Verify repository URL is correct
- Check network connectivity
- For private repos, ensure GitHub credentials are configured

### Development Notes

- Workspaces are created in `/tmp/brydge_codegen_*`
- Workspaces are preserved for debugging (can be cleaned up manually)
- Git operations require git to be installed
- Claude SDK requires Node.js for the CLI

## Architecture

### Agent Framework

The system uses a multi-agent architecture with the following components:

- **OrchestratorAgent**: Central LLM-powered coordinator
- **GitHubAgent**: Repository operations and code analysis
- **SlackAgent**: Message sending and notifications
- **JiraAgent**: Issue management and tracking
- **ConfluenceAgent**: Documentation management
- **WeaviateQueryAgent**: Vector search and knowledge retrieval
- **AnalysisAgent**: Cross-source synthesis and root cause analysis
- **CodeGenerationAgent**: Autonomous code generation with Claude SDK

### Database Schema

- **AgentExecution**: Primary execution records
- **AgentStep**: Individual step tracking
- **ApprovalGate**: Human-in-the-loop approval management
- **Document**: Vector store for knowledge base
- **User**: User management and authentication

### WebSocket Streaming

Real-time communication via WebSocket for:
- Chain-of-thought reasoning
- Action progress tracking
- Approval gate notifications
- Error reporting

## API Endpoints

### MCP Server

The Model Context Protocol (MCP) server exposes agent tools:

- `POST /api/mcp/init` - Initialize MCP server
- `GET /api/mcp/tools` - List available tools
- `POST /api/mcp/tools/{tool_name}/execute` - Execute tool
- `GET /api/mcp/health` - Health check

### Available Tools

- **GitHub**: `github_analyze_commits`, `github_find_prs`, `github_get_file`, `github_blame`
- **Slack**: `slack_get_conversation`, `slack_search_messages`, `slack_get_user`
- **Jira**: `jira_fetch_ticket`, `jira_get_related_tickets`, `jira_get_assignee_history`
- **Confluence**: `confluence_search_docs`, `confluence_get_page`
- **Weaviate**: `weaviate_semantic_search`, `weaviate_ask_question`
- **Analysis**: `analysis_synthesize_context`
- **Code Generation**: `codegen_generate_fix`

## Development

### Adding New Agents

1. Create agent class inheriting from `BaseAgent`
2. Implement `execute()` method with action dispatching
3. Use `stream_thought()`, `stream_action()`, `complete_action()`, `fail_action()`
4. Register in MCP server (`app/api/mcp_server.py`)
5. Update orchestrator agent type list

### Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test file
pytest tests/test_agents.py
```

### Code Quality

```bash
# Format code
black app/

# Lint code
flake8 app/

# Type checking
mypy app/
```

## Deployment

### Docker

```bash
# Build image
docker build -t brydge-backend .

# Run container
docker run -p 8000:8000 --env-file .env brydge-backend
```

### Heroku

```bash
# Deploy to Heroku
git push heroku main

# Run migrations
heroku run alembic upgrade head
```

## Monitoring

### Health Checks

- `GET /health` - Application health
- `GET /api/mcp/health` - MCP server health

### Logging

- Structured logging with JSON format
- WebSocket message tracking
- Agent execution metrics
- Error tracking and alerting

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Submit pull request

## License

[License information]
