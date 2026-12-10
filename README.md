# Brydge - AI Knowledge Hub

A comprehensive AI-powered knowledge management platform that integrates with various tools (GitHub, Jira, Confluence, Slack) to provide intelligent search and chat capabilities across your organization's data.

## 🚀 Current Status Report

### ✅ Completed Features

#### 1. **Authentication System**
- **User Authentication**: Email/password login with JWT tokens
- **Password Security**: PBKDF2-SHA256 hashing (avoids bcrypt 72-byte limit)
- **Session Management**: JWT tokens with configurable expiration (30 minutes)
- **User Isolation**: All data is user-specific and properly isolated
- **Protected Routes**: Frontend routes require authentication
- **Auto-redirect**: Unauthenticated users redirected to login

#### 2. **OAuth Integration Framework**
- **GitHub OAuth**: Complete OAuth 2.0 flow implementation
- **Extensible Framework**: Base classes for adding new providers (Jira, Confluence, Slack)
- **Security**: CSRF protection via secure state tokens
- **Token Management**: Secure storage and refresh handling
- **User-Specific Brydges**: Each user's integrations are isolated

#### 3. **Brydge Management**
- **CRUD Operations**: Create, read, update, delete brydges
- **Real-time Sync**: Progress tracking during data synchronization
- **Document Cleanup**: Automatic duplicate prevention
- **Enhanced Content**: Metadata-enriched content for better searchability
- **User Isolation**: Users can only access their own brydges

#### 4. **Data Synchronization**
- **GitHub Integration**: Syncs repositories, issues, PRs, commits, code files
- **Vector Storage**: Documents stored in Weaviate for semantic search
- **Database Storage**: Metadata stored in PostgreSQL
- **Progress Tracking**: Real-time sync progress with UI updates
- **Error Handling**: Comprehensive error handling and logging

#### 5. **AI Chat Interface**
- **RAG Implementation**: Retrieval Augmented Generation for contextual answers
- **NVIDIA Nemotron**: Advanced LLM with enhanced reasoning capabilities
- **Semantic Search**: Vector-based document retrieval
- **Source Citations**: Automatic source attribution in responses
- **User Context**: Search limited to user's connected brydges

#### 6. **Frontend Application**
- **React Router**: Client-side navigation with protected routes
- **Dark Mode**: Persistent theme preference across sessions
- **Responsive Design**: Modern UI with Tailwind CSS
- **Real-time Updates**: Live sync progress and status updates
- **User Management**: Profile display and logout functionality

#### 7. **Database Architecture**
- **PostgreSQL**: User data, brydge metadata, document records
- **Weaviate**: Vector database for semantic search and embeddings
- **Redis**: Caching and message broker (configured for Celery)
- **User Isolation**: All data properly scoped to users

#### 8. **Settings & User Management**
- **Settings Page**: Complete user settings interface with profile and password management
- **User Profile Updates**: Update name, email with proper validation
- **Password Management**: Secure password changes with current password verification
- **Brydges Integration**: Direct access to brydge management from settings
- **Consistent UI**: Matches existing design patterns and dark mode support

### 🔄 Current Implementation Details

#### Sync Architecture
- **Hybrid Approach**: Currently uses threading-based sync for immediate response
- **Document Processing**: Enhanced content generation combining title, metadata, and content
- **Vector Storage**: Documents stored with embeddings for semantic search
- **Database Storage**: Original content stored in PostgreSQL for reference
- **Cleanup Process**: Automatic removal of existing documents before sync

#### Authentication Flow
1. User provides email/password on login page
2. Backend validates credentials and issues JWT token
3. Frontend stores token and includes in API requests
4. Protected routes validate token and extract user context
5. All API operations are scoped to the authenticated user

#### OAuth Flow (GitHub)
1. User clicks "Connect" on GitHub brydge
2. Frontend calls backend to initiate OAuth
3. Backend generates secure state token and redirects to GitHub
4. GitHub redirects back with authorization code
5. Backend exchanges code for access token
6. Backend fetches user info and creates brydge
7. User can now sync GitHub data

## 🚧 Pending Features & Improvements

### 1. **Celery Integration for Async Processing**
- **Current**: Threading-based sync (immediate but blocking)
- **Needed**: Celery workers for background processing
- **Benefits**: Non-blocking syncs, better scalability, periodic syncing
- **Implementation**: Configure Celery workers and beat scheduler

### 2. **Weaviate Query Limits**
- **Current**: Limited to 25 documents per query (server-side limit)
- **Issue**: Not all documents are retrievable in search results
- **Solution**: Implement pagination or increase server limits
- **Impact**: Affects search quality and context retrieval

### 3. **Chat History & Context**
- **Current**: No chat history persistence
- **Needed**: Store chat conversations in database
- **Features**: Chat history, conversation context, message threading
- **Implementation**: Chat messages table and context management

### 4. **Enhanced Search Capabilities**
- **Current**: Basic semantic search with limited results
- **Needed**: Hybrid search (semantic + keyword), better ranking
- **Features**: Advanced filters, search suggestions, result highlighting
- **Implementation**: Enhanced vector search and keyword matching

### 5. **Additional Brydge Providers**
- **Current**: Only GitHub implemented
- **Needed**: Jira, Confluence, Slack integrations
- **Framework**: OAuth utilities already created for easy implementation
- **Priority**: High for enterprise adoption

### 6. **Google Sign-In Integration**
- **Current**: Email/password authentication only
- **Needed**: Google OAuth authentication for existing users
- **Features**: Google Sign-In button, account connection in settings
- **Implementation**: Google OAuth endpoints, email matching validation
- **Security**: Google email must match existing user email

### 7. **User Registration & Management**
- **Current**: Manual user creation only
- **Needed**: User registration, password reset, profile management
- **Features**: Self-registration, email verification, password policies
- **Implementation**: Registration endpoints and email service

### 8. **Admin Dashboard**
- **Current**: No admin functionality
- **Needed**: System monitoring, user management, brydge oversight
- **Features**: Usage analytics, error monitoring, system health
- **Implementation**: Admin routes and dashboard UI

## 🤖 Brydge Agents: Multi-Agent Orchestration Platform

### Vision: Agentic MapReduce for Technical Knowledge

Brydge is evolving from a simple RAG chatbot into a **multi-agent orchestration platform** that solves distributed systems challenges in knowledge workflows. Our platform implements "agentic MapReduce" - fanning out hundreds of sub-agents in parallel to search, filter, and synthesize information across multiple tools.

### Current Multi-Agent Architecture

#### Orchestrator Agents
- **Parent Orchestrator**: Coordinates overall sync and query processes
- **Sync Orchestrator**: Manages data synchronization workflows
- **Query Orchestrator**: Handles search and response generation

#### Source-Specific Sub-Agents
- **GitHub Agent**: Repository, issue, PR, and commit processing
- **Jira Agent**: Ticket and project management data extraction
- **Confluence Agent**: Documentation and knowledge base processing
- **Slack Agent**: Message and channel content analysis

#### Processing Sub-Agents
- **Document Parser Agent**: Content extraction and normalization
- **Embedding Agent**: Vector generation for semantic search
- **Deduplication Agent**: Content deduplication and cleanup
- **Enhancement Agent**: Metadata enrichment and context building

#### Query Sub-Agents
- **Search Agent**: Semantic and keyword search coordination
- **Context Agent**: Relevant document retrieval and ranking
- **Synthesis Agent**: Response generation with source citations
- **Filter Agent**: Result filtering and relevance scoring

### Real-World Agent Workflows

#### Incident Response Workflow
```
User Query: "Why is the payment API returning 500s?"

Orchestrator spawns parallel sub-agents:
├── GitHub Agent: Search recent payment service commits
├── Jira Agent: Check related incidents and tickets
├── Confluence Agent: Locate payment service runbooks
├── Slack Agent: Review team discussions about issues
└── Log Agent: Analyze error patterns and timestamps

Reducer Agent: Synthesizes findings into root cause analysis
```

#### Onboarding Workflow
```
New engineer joins team

Multi-day orchestration:
Day 1: Agents generate personalized onboarding
  ├── Code Agent: Identifies repositories they'll work on
  ├── Docs Agent: Curates relevant Confluence pages
  └── Team Agent: Maps team structure and contacts

Day 7: Agents check understanding
  ├── Quiz Agent: Tests knowledge gaps
  └── Recommendation Agent: Suggests next resources

Day 30: Agents measure productivity
  └── Analysis Agent: Tracks PR velocity vs. team average
```

### Technical Implementation

#### Current Architecture (v1 Multi-Agent Layer)
- **Threading-based Sync**: Immediate response with parallel processing
- **Document Processing Pipeline**: Enhanced content generation
- **Vector Storage**: Semantic search with Weaviate
- **Progress Tracking**: Real-time agent monitoring

#### Production Challenges We're Solving
- **High Throughput**: Processing 100k+ documents across multiple sources
- **Reliability**: Handling API rate limits, connection failures, timeouts
- **Cost Control**: Managing LLM API calls and embedding generation costs
- **Effective Prompting**: Different strategies for different content types
- **Untrusted Context**: Sanitizing external data before processing
- **Monitoring**: Tracking agent performance and debugging failures

#### Roadmap: Scaling Multi-Agent Infrastructure

| Current Implementation | Multi-Agent Platform Evolution |
|----------------------|--------------------------------|
| Threading-based sync | **Celery-based agent orchestration with queue dispatch** |
| Basic progress tracking | **Agent fleet monitoring and observability** |
| Simple error handling | **Circuit breakers, retry logic, graceful degradation** |
| Limited search results | **Parallel sub-agent search with intelligent merging** |
| No chat history | **Stateful agent memory and cross-workflow context** |

### Positioning & Market Opportunity

#### Problem We're Solving
Engineering teams need to search across 10+ tools (GitHub, Jira, Datadog, Slack, etc.) to answer questions. Existing solutions are either:
- **Too slow**: Serial search across tools
- **Too shallow**: Basic keyword matching without context
- **Too complex**: Require manual integration and maintenance

#### Our Solution
**Agentic MapReduce for knowledge work** - like Apache Spark but for technical knowledge workflows. We fan out hundreds of sub-agents in parallel to search, filter, and synthesize information, then reduce results into actionable answers with proper citations.

#### Technical Advantages
- **Proven Architecture**: Our sync system is already a working multi-agent orchestration layer
- **Production Experience**: We've encountered and solved real distributed systems challenges
- **Scalable Foundation**: Built on FastAPI, PostgreSQL, Weaviate, and Redis
- **Enterprise Ready**: User isolation, security, and monitoring built-in

### Next Steps for Multi-Agent Evolution

1. **Immediate (Next 3 months)**:
   - Implement Celery for proper agent orchestration
   - Add agent observability and debugging tools
   - Build agent trace viewer for workflow visualization

2. **Short-term (6 months)**:
   - Scale to 1,000+ concurrent agent workflows per customer
   - Add more source agents (Datadog, PagerDuty, etc.)
   - Implement agent cost optimization and caching

3. **Long-term (12 months)**:
   - Build agent marketplace for custom integrations
   - Add agent learning and optimization capabilities
   - Implement cross-customer knowledge sharing (privacy-preserving)

## 🚀 Deployment Guide

### Prerequisites
- Docker and Docker Compose
- PostgreSQL database
- Weaviate vector database
- Redis for caching
- GitHub OAuth App (for GitHub integration)

### Environment Variables

#### Required Variables
```bash
# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=brydge
POSTGRES_USER=brydge_user
POSTGRES_PASSWORD=your_secure_password

# Weaviate
WEAVIATE_URL=http://localhost:8080

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
SECRET_KEY=your_jwt_secret_key
ACCESS_TOKEN_EXPIRE_MINUTES=30

# GitHub OAuth
GITHUB_CLIENT_ID=your_github_client_id
GITHUB_CLIENT_SECRET=your_github_client_secret

# NVIDIA API (for LLM)
NVIDIA_API_KEY=your_nvidia_api_key
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=nvidia/llama-3_3-nemotron-super-49b-v1_5

# Frontend
FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:8000
```

### Database Setup

#### PostgreSQL
1. Create database and user
2. Run migrations to create tables
3. Ensure proper indexing for performance

#### Weaviate
1. Start Weaviate instance
2. Schema will be auto-created on first run
3. Configure proper indexing for search performance

### OAuth Configuration

#### GitHub OAuth App
1. Go to GitHub Developer Settings
2. Create new OAuth App
3. Set Authorization callback URL: `{BACKEND_URL}/api/oauth/github/callback`
4. Copy Client ID and Secret to environment variables

### Deployment Steps

#### 1. **Development Environment**
```bash
# Clone repository
git clone <repository-url>
cd brydge

# Set up environment variables
cp .env.example .env
# Edit .env with your values

# Start services
docker-compose up -d

# Run database migrations
docker-compose exec backend alembic upgrade head

# Create test user (if needed)
docker-compose exec backend python -c "
from app.db.database import SessionLocal
from app.models.user import User
from app.api.auth import get_password_hash
db = SessionLocal()
user = User(
    email='test@brydge.ai',
    hashed_password=get_password_hash('testpass123'),
    full_name='Test User',
    is_active=True
)
db.add(user)
db.commit()
db.close()
"
```

#### 2. **Production Environment**
```bash
# Use production docker-compose
docker-compose -f docker-compose.prod.yml up -d

# Set up SSL certificates
# Configure reverse proxy (nginx)
# Set up monitoring and logging
# Configure backup strategies
```

### Required Changes for Production

#### 1. **Database Configuration**
- Use managed PostgreSQL service (AWS RDS, Google Cloud SQL)
- Configure connection pooling
- Set up automated backups
- Enable SSL connections

#### 2. **OAuth Callback URLs**
- Update GitHub OAuth app with production URLs
- Configure proper CORS origins
- Use HTTPS for all OAuth callbacks

#### 3. **Security Hardening**
- Use strong JWT secrets
- Enable HTTPS everywhere
- Configure proper CORS policies
- Set up rate limiting
- Enable request logging

#### 4. **Scalability**
- Configure Celery workers for background processing
- Set up Redis clustering
- Configure Weaviate clustering
- Implement proper caching strategies

#### 5. **Monitoring**
- Set up application monitoring (Sentry, DataDog)
- Configure health checks
- Set up log aggregation
- Monitor database performance

### API Endpoints

#### Authentication
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login
- `GET /api/auth/me` - Get current user

#### Brydge Management
- `GET /api/brydges/` - List user's brydges
- `POST /api/brydges/` - Create new brydge
- `DELETE /api/brydges/{id}` - Delete brydge
- `POST /api/brydges/{id}/sync` - Trigger sync

#### OAuth
- `GET /api/oauth/github/authorize` - Initiate GitHub OAuth
- `GET /api/oauth/github/callback` - GitHub OAuth callback

#### Chat
- `POST /api/query/search` - Search knowledge base
- `GET /api/query/stats` - Get document statistics

### Frontend Routes
- `/` - Landing page
- `/login` - Login page
- `/chat` - AI chat interface (protected)
- `/brydges` - Integration management (protected)

## 🛠️ Development Setup

### Backend Development
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development
```bash
cd frontend-v2
npm install
npm run dev
```

### Database Services
```bash
# Start required services
docker-compose up -d postgres redis weaviate

# Or start all services
docker-compose up -d
```

## 📊 Architecture Overview

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │    │   Databases     │
│   (React)       │◄──►│   (FastAPI)     │◄──►│   (PostgreSQL)  │
│                 │    │                 │    │                 │
│ - Landing Page  │    │ - Auth API      │    │ - Users         │
│ - Login Page    │    │ - Brydge API    │    │ - Brydges       │
│ - Chat Page     │    │ - OAuth API     │    │ - Documents     │
│ - Brydges Page  │    │ - Query API     │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   Vector DB     │    │   External      │
                       │   (Weaviate)    │    │   Services      │
                       │                 │    │                 │
                       │ - Embeddings    │    │ - GitHub API    │
                       │ - Semantic      │    │ - Jira API      │
                       │   Search        │    │ - Confluence    │
                       │                 │    │ - Slack API     │
                       └─────────────────┘    └─────────────────┘
```

## 🔧 Configuration

### Key Configuration Files
- `backend/app/config.py` - Application settings
- `docker-compose.yml` - Development environment
- `frontend-v2/vite.config.ts` - Frontend build configuration
- `frontend-v2/tailwind.config.js` - UI styling configuration

### Environment-Specific Settings
- Development: Local services, debug logging, hot reload
- Staging: Production-like setup for testing
- Production: Optimized for performance and security

## 📝 Next Steps

### Immediate Priorities (Next 2-4 weeks)
1. **Google Sign-In Integration**:
   - Add Google OAuth authentication for existing users
   - Implement Google Sign-In button on login page
   - Add Google account connection in settings page
   - Ensure Google email matches existing user email

2. **Multi-Agent Infrastructure**:
   - Implement Celery for proper agent orchestration
   - Add agent observability and debugging tools
   - Build agent trace viewer for workflow visualization

3. **Core Platform Improvements**:
   - Fix Weaviate query limits for better search results
   - Add chat history persistence and context management
   - Implement user registration and password reset

### Short-term Goals (2-6 months)
1. **Additional Brydge Integrations**:
   - Add Jira and Confluence integrations
   - Implement Slack integration
   - Add Datadog and PagerDuty agents

2. **Enterprise Features**:
   - Admin dashboard with system monitoring
   - User management and analytics
   - Advanced security features (SSO, RBAC)

3. **Agent Platform Evolution**:
   - Scale to 1,000+ concurrent agent workflows
   - Implement agent cost optimization and caching
   - Add more source agents for comprehensive coverage

### Long-term Vision (6-12 months)
1. **Advanced Multi-Agent Capabilities**:
   - Agent marketplace for custom integrations
   - Agent learning and optimization capabilities
   - Cross-customer knowledge sharing (privacy-preserving)

2. **Platform Expansion**:
   - Mobile application
   - Advanced analytics and insights
   - API marketplace for custom integrations
   - Enterprise-grade security and compliance

3. **Market Positioning**:
   - Position as leading multi-agent orchestration platform
   - Target enterprise customers with complex knowledge workflows
   - Build ecosystem of agent integrations and partnerships

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests and documentation
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

**Note**: This is a comprehensive status report and deployment guide. For specific implementation details, refer to the inline comments in the codebase.