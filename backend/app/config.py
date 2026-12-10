# Settings, env vars
from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # App settings
    APP_NAME: str = "FLOW — AI Engineering Workflow Orchestration"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "your-secret-key-change-in-production"
    
    # Database
    DATABASE_URL: str = "postgresql://knowledge_user:knowledge_pass@localhost:5432/knowledge_db"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Vector Database
    WEAVIATE_URL: str = "http://localhost:8080"
    WEAVIATE_API_KEY: str = ""
    
    # LLM Provider (openai or nvidia)
    LLM_PROVIDER: str = "nvidia"  # "openai" or "nvidia"
    
    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    
    # NVIDIA
    NVIDIA_API_KEY: str = ""
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    
    # Current Model - Fast 8B for orchestrator planning
    NVIDIA_MODEL: str = "meta/llama-3.1-8b-instruct"
    
    # Previous models (commented out for easy rollback)
    # NVIDIA_MODEL: str = "meta/llama-3.1-70b-instruct"  # 70B - slower but more capable
    # NVIDIA_MODEL: str = "nvidia/llama-3_3-nemotron-super-49b-v1_5"  # Nemotron - reasoning model
    
    NVIDIA_EMBEDDING_MODEL: str = "nvidia/nv-embedqa-e5-v5"  # or nvidia/nv-embed-v1
    
    # Anthropic/Claude (for Code Generation Agent)
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"  # Latest Sonnet with extended thinking
    # Claude CLI can be in node_modules/.bin (Heroku) or global PATH (local)
    CLAUDE_CLI_PATH: str = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "node_modules", ".bin", "claude") if os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "node_modules", ".bin", "claude")) else "claude"
    
    # GitHub OAuth
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    
    # Jira OAuth
    JIRA_CLIENT_ID: str = ""
    JIRA_CLIENT_SECRET: str = ""
    
    # Confluence OAuth
    CONFLUENCE_CLIENT_ID: str = ""
    CONFLUENCE_CLIENT_SECRET: str = ""
    
    # Slack OAuth
    SLACK_CLIENT_ID: str = ""
    SLACK_CLIENT_SECRET: str = ""
    SLACK_SIGNING_SECRET: str = ""
    
    # URLs
    FRONTEND_URL: str = "https://brydge-7f8336bfba05.herokuapp.com"
    BACKEND_URL: str = "https://brydge-7f8336bfba05.herokuapp.com"
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:8501",
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:8501",
        "https://brydge.herokuapp.com",
        "https://brydge-7f8336bfba05.herokuapp.com",
        "https://*.herokuapp.com",  # Allow any Heroku subdomain
    ]
    
    # JWT
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # WebSocket settings
    WEBSOCKET_HEARTBEAT_INTERVAL: int = 30  # seconds between ping/pong
    WEBSOCKET_MESSAGE_QUEUE_SIZE: int = 100  # max queued messages per connection
    WEBSOCKET_MAX_CONNECTIONS_PER_EXECUTION: int = 10  # prevent abuse
    
    # Sync settings
    SYNC_INTERVAL_HOURS: int = 6
    MAX_DOCUMENTS_PER_SYNC: int = 1000
    
    # Embedding settings
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()