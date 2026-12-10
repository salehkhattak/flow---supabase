"""
Demo Data Seeding Script - Fixed Version

This script populates the database with realistic demo data for Jira tickets and Confluence pages.
It creates a demo user, demo brydges, and populates the documents table with mock data that
can be used for testing agents and demonstrating the system.

## Usage

### Basic Usage
```bash
# From the backend directory
python -m app.db.seed_demo_data
```

### Docker Usage
```bash
# Using Docker Compose
docker-compose exec backend python -m app.db.seed_demo_data

# Or using make (if targets are added)
make seed-demo
```

## What This Script Creates

### Demo User
- **Email**: demo@brydge.ai
- **Password**: demo123
- **Full Name**: Demo User
- **Status**: Active user with standard permissions

### Demo Brydges
- **Jira Brydge**: Connected to demo.atlassian.net with project key "DEMO"
- **Confluence Brydge**: Connected to demo.atlassian.net with space key "ENG"
- Both brydges are marked as active with completed sync status

### Demo Data
- **15 Jira Tickets**: Covering various scenarios including:
  - Authentication bugs and security issues
  - API development and rate limiting
  - Performance optimization tasks
  - Mobile responsiveness fixes
  - Data export features
  - Memory leaks and critical issues
  - Documentation updates
  - Search optimization with ML
  - Email notification problems
  - CI/CD pipeline setup
  - User permissions and RBAC
  - UI/UX improvements (dark mode)
  - Caching strategies
  - Error tracking integration

- **8 Confluence Pages**: Engineering documentation including:
  - Team onboarding guides
  - API documentation (v2)
  - System architecture overview
  - Deployment processes
  - Code review best practices
  - Incident response playbooks
  - Testing strategies
  - Database schema documentation

## Data Structure

All demo data is stored in the existing `documents` table using the flexible `doc_metadata` JSONB field:

### Jira Tickets
- `doc_metadata.type`: "jira_ticket"
- `doc_metadata.status`: "In Progress", "To Do", "Done", "In Review"
- `doc_metadata.priority`: "Critical", "High", "Medium", "Low"
- `doc_metadata.assignee`: Email addresses of team members
- `doc_metadata.labels`: Array of relevant tags
- `doc_metadata.story_points`: Story point estimates
- `doc_metadata.sprint`: Sprint assignments

### Confluence Pages
- `doc_metadata.type`: "confluence_page"
- `doc_metadata.space`: Space key (e.g., "ENG")
- `doc_metadata.author`: Page author email
- `doc_metadata.version`: Page version number
- `doc_metadata.labels`: Array of page tags

## Features

### Idempotent Design
- Safe to run multiple times without creating duplicates
- Checks for existing demo user and brydges before creating new ones
- Preserves existing data if already present

### Realistic Content
- Content reflects actual engineering scenarios
- Varied timestamps to simulate organic data creation
- Different statuses, priorities, and assignees for diversity
- Searchable content with relevant keywords

### Agent Compatibility
- Data is structured for seamless integration with Jira and Confluence agents
- Compatible with existing vector search infrastructure
- Uses established Document model patterns

## Purpose

This demo data is designed for:
- **Testing Agents**: Validating Jira and Confluence agent functionality
- **Multi-Agent Demonstrations**: Showcasing orchestration across different data sources
- **Semantic Search**: Demonstrating search capabilities across document types
- **YC Demo Preparation**: Realistic data for investor demonstrations
- **Development**: Quick setup of demo environment for developers

## Technical Notes

- Uses existing `Document` model with `doc_metadata` JSONB field
- Leverages `TimestampMixin` for automatic timestamps
- Follows existing database relationship patterns
- Compatible with Weaviate vector search
- Integrates with existing brydge management system

## Troubleshooting

### Common Issues
1. **Database Connection**: Ensure PostgreSQL is running and accessible
2. **Import Errors**: Verify all required models are properly imported
3. **Permission Issues**: Ensure database user has write permissions

### Reset Demo Data
To completely reset demo data:
```sql
-- Delete all demo documents
DELETE FROM documents WHERE brydge_id IN (
    SELECT id FROM brydges WHERE user_id = (
        SELECT id FROM users WHERE email = 'demo@brydge.ai'
    )
);

-- Delete demo brydges
DELETE FROM brydges WHERE user_id = (
    SELECT id FROM users WHERE email = 'demo@brydge.ai'
);

-- Delete demo user
DELETE FROM users WHERE email = 'demo@brydge.ai';
```

## Development Notes

This script is designed for demo and testing purposes only. In production:
- Use proper data migration scripts
- Implement proper data validation
- Add comprehensive error handling
- Consider data privacy and security implications

The script follows the existing codebase patterns and maintains consistency with the current architecture.
"""

from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from typing import List
from app.db.database import SessionLocal
from app.models import User, Brydge, Document
from app.api.auth import get_password_hash


def get_or_create_demo_user(db: Session) -> User:
    """Get or create the demo user"""
    demo_user = db.query(User).filter(User.email == "demo@brydge.ai").first()
    
    if demo_user:
        print("Demo user already exists")
        return demo_user
    
    # Create new demo user
    demo_user = User(
        email="demo@brydge.ai",
        hashed_password=get_password_hash("demo123"),
        full_name="Demo User",
        is_active=True,
        is_superuser=False
    )
    
    db.add(demo_user)
    db.commit()
    db.refresh(demo_user)
    
    print("Created demo user: demo@brydge.ai")
    return demo_user


def create_demo_brydges(db: Session, user_id: int) -> tuple[Brydge, Brydge]:
    """Create demo Jira and Confluence brydges for the user"""
    # Check if demo brydges already exist
    existing_jira = db.query(Brydge).filter(
        Brydge.user_id == user_id,
        Brydge.brydge_type == "jira"
    ).first()
    
    existing_confluence = db.query(Brydge).filter(
        Brydge.user_id == user_id,
        Brydge.brydge_type == "confluence"
    ).first()
    
    # Create Jira brydge if it doesn't exist
    if existing_jira is None:
        jira_brydge = Brydge(
            user_id=user_id,
            brydge_type="jira",
            access_token="DEMO_JIRA_TOKEN",
            refresh_token=None,
            token_expires_at=None,
            brydge_config={"site_url": "https://demo.atlassian.net", "project_key": "DEMO"},
            is_active=True,
            last_sync_at=datetime.now(timezone.utc),
            sync_status="completed",
            sync_progress=100
        )
        db.add(jira_brydge)
        print("Created demo Jira brydge")
    else:
        jira_brydge = existing_jira
        print("Reusing existing Jira brydge")
    
    # Create Confluence brydge if it doesn't exist
    if existing_confluence is None:
        confluence_brydge = Brydge(
            user_id=user_id,
            brydge_type="confluence",
            access_token="DEMO_CONFLUENCE_TOKEN",
            refresh_token=None,
            token_expires_at=None,
            brydge_config={"site_url": "https://demo.atlassian.net", "space_key": "ENG"},
            is_active=True,
            last_sync_at=datetime.now(timezone.utc),
            sync_status="completed",
            sync_progress=100
        )
        db.add(confluence_brydge)
        print("Created demo Confluence brydge")
    else:
        confluence_brydge = existing_confluence
        print("Reusing existing Confluence brydge")
    
    db.commit()
    db.refresh(jira_brydge)
    db.refresh(confluence_brydge)
    
    return jira_brydge, confluence_brydge


def create_jira_tickets(db: Session, brydge_id: int) -> List[Document]:
    """Create 15 realistic Jira tickets as Document records"""
    
    now = datetime.now(timezone.utc)
    created_count = 0
    skipped_count = 0
    
    # Define ticket data
    ticket_data = [
        {
            "source_id": "DEMO-101",
            "title": "Users unable to login after password reset",
            "content": "Multiple users reporting 401 errors when attempting to login after using the password reset flow. The reset email is received successfully, but the new password is not being accepted. Error logs show 'Invalid credentials' even with correct password. Affects approximately 15% of password reset attempts in the last 24 hours.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "In Progress",
                "priority": "High",
                "assignee": "sarah.chen@demo.com",
                "reporter": "john.doe@demo.com",
                "issue_type": "Bug",
                "labels": ["authentication", "critical"],
                "story_points": 5,
                "sprint": "Sprint 23"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-101",
            "created_at": now - timedelta(days=2),
            "updated_at": now - timedelta(hours=4)
        },
        {
            "source_id": "DEMO-102",
            "title": "Implement rate limiting for public API endpoints",
            "content": "Add rate limiting middleware to prevent API abuse. Requirements: 100 requests per minute for authenticated users, 20 requests per minute for unauthenticated. Return 429 status with Retry-After header. Use Redis for distributed rate limiting across multiple server instances.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "To Do",
                "priority": "Medium",
                "assignee": "mike.johnson@demo.com",
                "reporter": "product@demo.com",
                "issue_type": "Story",
                "labels": ["api", "security"],
                "story_points": 8,
                "sprint": "Sprint 24"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-102",
            "created_at": now - timedelta(days=5),
            "updated_at": now - timedelta(days=1)
        },
        {
            "source_id": "DEMO-103",
            "title": "Slow query performance on user dashboard",
            "content": "Dashboard loading time has increased to 8-12 seconds for users with large datasets. Profiling shows N+1 query problem in the activity feed component. Need to optimize with eager loading and add database indexes on user_id and created_at columns.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "In Review",
                "priority": "High",
                "assignee": "sarah.chen@demo.com",
                "reporter": "ops@demo.com",
                "issue_type": "Bug",
                "labels": ["performance", "database"],
                "story_points": 3,
                "sprint": "Sprint 23"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-103",
            "created_at": now - timedelta(days=7),
            "updated_at": now - timedelta(hours=2)
        },
        {
            "source_id": "DEMO-104",
            "title": "Add Slack notifications for critical alerts",
            "content": "Integrate with Slack API to send notifications when system alerts are triggered. Should support channel selection, message formatting with blocks, and threading for related alerts. Include @mention support for on-call engineers.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "Done",
                "priority": "Medium",
                "assignee": "alex.kim@demo.com",
                "reporter": "devops@demo.com",
                "issue_type": "Story",
                "labels": ["integration", "slack"],
                "story_points": 5,
                "sprint": "Sprint 22"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-104",
            "created_at": now - timedelta(days=14),
            "updated_at": now - timedelta(days=3)
        },
        {
            "source_id": "DEMO-105",
            "title": "Fix mobile layout issues on settings page",
            "content": "Settings page is not responsive on mobile devices. Form inputs are cut off, buttons overlap, and navigation menu doesn't collapse properly on screens smaller than 768px. Affects iOS and Android users.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "To Do",
                "priority": "Low",
                "assignee": "emma.wilson@demo.com",
                "reporter": "qa@demo.com",
                "issue_type": "Bug",
                "labels": ["frontend", "mobile", "ui"],
                "story_points": 2,
                "sprint": "Sprint 24"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-105",
            "created_at": now - timedelta(days=3),
            "updated_at": now - timedelta(days=3)
        },
        {
            "source_id": "DEMO-106",
            "title": "Implement CSV export for analytics reports",
            "content": "Users need ability to export analytics data to CSV format. Should include all visible columns, respect current filters, and handle large datasets (up to 100k rows) with streaming export. Add download progress indicator.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "In Progress",
                "priority": "Medium",
                "assignee": "mike.johnson@demo.com",
                "reporter": "product@demo.com",
                "issue_type": "Feature",
                "labels": ["analytics", "export"],
                "story_points": 8,
                "sprint": "Sprint 23"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-106",
            "created_at": now - timedelta(days=6),
            "updated_at": now - timedelta(hours=1)
        },
        {
            "source_id": "DEMO-107",
            "title": "Memory leak in WebSocket connection handler",
            "content": "Production servers showing gradual memory increase over 24-48 hours, requiring restart. Heap dump analysis indicates WebSocket connections are not being properly cleaned up when clients disconnect. Affects all production instances.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "In Progress",
                "priority": "Critical",
                "assignee": "sarah.chen@demo.com",
                "reporter": "ops@demo.com",
                "issue_type": "Bug",
                "labels": ["critical", "memory", "websocket"],
                "story_points": 5,
                "sprint": "Sprint 23"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-107",
            "created_at": now - timedelta(days=1),
            "updated_at": now - timedelta(minutes=30)
        },
        {
            "source_id": "DEMO-108",
            "title": "Update API documentation for v2 endpoints",
            "content": "API v2 endpoints are live but documentation is outdated. Need to update OpenAPI spec, add examples for new authentication flow, document breaking changes, and create migration guide for v1 users.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "To Do",
                "priority": "Medium",
                "assignee": "alex.kim@demo.com",
                "reporter": "product@demo.com",
                "issue_type": "Task",
                "labels": ["documentation", "api"],
                "story_points": 3,
                "sprint": "Sprint 24"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-108",
            "created_at": now - timedelta(days=4),
            "updated_at": now - timedelta(days=4)
        },
        {
            "source_id": "DEMO-109",
            "title": "Improve search relevance with semantic search",
            "content": "Current keyword-based search returns poor results for natural language queries. Implement semantic search using embeddings and vector similarity. Should support typo tolerance, synonym matching, and contextual understanding.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "In Review",
                "priority": "High",
                "assignee": "emma.wilson@demo.com",
                "reporter": "product@demo.com",
                "issue_type": "Story",
                "labels": ["search", "ml", "embeddings"],
                "story_points": 13,
                "sprint": "Sprint 23"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-109",
            "created_at": now - timedelta(days=10),
            "updated_at": now - timedelta(hours=5)
        },
        {
            "source_id": "DEMO-110",
            "title": "Email notifications not being sent",
            "content": "Users reporting they're not receiving email notifications for mentions and replies. SMTP logs show connection timeouts to email service provider. May be related to recent firewall rule changes.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "To Do",
                "priority": "High",
                "assignee": None,
                "reporter": "support@demo.com",
                "issue_type": "Bug",
                "labels": ["email", "notifications"],
                "story_points": 2,
                "sprint": None
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-110",
            "created_at": now - timedelta(hours=8),
            "updated_at": now - timedelta(hours=8)
        },
        {
            "source_id": "DEMO-111",
            "title": "Set up automated deployment pipeline",
            "content": "Configure GitHub Actions for automated testing and deployment. Pipeline should run tests on PR, build Docker images, deploy to staging on merge to main, and require manual approval for production deployment.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "Done",
                "priority": "Medium",
                "assignee": "mike.johnson@demo.com",
                "reporter": "devops@demo.com",
                "issue_type": "Story",
                "labels": ["devops", "ci-cd"],
                "story_points": 8,
                "sprint": "Sprint 22"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-111",
            "created_at": now - timedelta(days=21),
            "updated_at": now - timedelta(days=10)
        },
        {
            "source_id": "DEMO-112",
            "title": "Implement role-based access control",
            "content": "Add RBAC system with roles: Admin, Editor, Viewer. Admins can manage users and settings, Editors can create/edit content, Viewers have read-only access. Should integrate with existing authentication system.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "In Progress",
                "priority": "High",
                "assignee": "sarah.chen@demo.com",
                "reporter": "security@demo.com",
                "issue_type": "Story",
                "labels": ["security", "permissions"],
                "story_points": 13,
                "sprint": "Sprint 23"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-112",
            "created_at": now - timedelta(days=9),
            "updated_at": now - timedelta(hours=6)
        },
        {
            "source_id": "DEMO-113",
            "title": "Add dark mode theme support",
            "content": "Implement dark mode theme with toggle in user preferences. Should respect system preferences by default, persist user choice, and ensure all components have proper dark mode styling with sufficient contrast ratios.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "To Do",
                "priority": "Low",
                "assignee": "emma.wilson@demo.com",
                "reporter": "product@demo.com",
                "issue_type": "Feature",
                "labels": ["frontend", "ui", "theme"],
                "story_points": 5,
                "sprint": "Sprint 24"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-113",
            "created_at": now - timedelta(days=2),
            "updated_at": now - timedelta(days=2)
        },
        {
            "source_id": "DEMO-114",
            "title": "Implement Redis caching for frequently accessed data",
            "content": "Add Redis caching layer for user profiles, configuration data, and API responses. Should reduce database load by 60-70%. Implement cache invalidation strategy and set appropriate TTLs for different data types.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "In Review",
                "priority": "Medium",
                "assignee": "alex.kim@demo.com",
                "reporter": "ops@demo.com",
                "issue_type": "Story",
                "labels": ["performance", "caching", "redis"],
                "story_points": 8,
                "sprint": "Sprint 23"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-114",
            "created_at": now - timedelta(days=12),
            "updated_at": now - timedelta(days=1)
        },
        {
            "source_id": "DEMO-115",
            "title": "Integrate Sentry for error tracking",
            "content": "Set up Sentry integration for frontend and backend error tracking. Should capture unhandled exceptions, API errors, and performance issues. Configure alerts for critical errors and set up error grouping.",
            "doc_metadata": {
                "type": "jira_ticket",
                "status": "Done",
                "priority": "Medium",
                "assignee": "mike.johnson@demo.com",
                "reporter": "devops@demo.com",
                "issue_type": "Task",
                "labels": ["monitoring", "errors"],
                "story_points": 3,
                "sprint": "Sprint 22"
            },
            "source_url": "https://demo.atlassian.net/browse/DEMO-115",
            "created_at": now - timedelta(days=18),
            "updated_at": now - timedelta(days=8)
        }
    ]
    
    # Process each ticket individually
    for ticket_info in ticket_data:
        # Check if ticket already exists
        existing_ticket = db.query(Document).filter(
            Document.brydge_id == brydge_id,
            Document.source_id == ticket_info["source_id"]
        ).first()
        
        if existing_ticket:
            skipped_count += 1
            continue
        
        # Create new ticket
        ticket = Document(
            brydge_id=brydge_id,
            source_id=ticket_info["source_id"],
            title=ticket_info["title"],
            content=ticket_info["content"],
            doc_metadata=ticket_info["doc_metadata"],
            source_url=ticket_info["source_url"],
            created_at=ticket_info["created_at"],
            updated_at=ticket_info["updated_at"]
        )
        db.add(ticket)
        created_count += 1
    
    db.commit()
    print(f"Jira tickets: {created_count} created, {skipped_count} skipped")
    return []


def create_confluence_pages(db: Session, brydge_id: int) -> List[Document]:
    """Create 8 realistic Confluence pages as Document records"""
    
    now = datetime.now(timezone.utc)
    created_count = 0
    skipped_count = 0
    
    # Define page data
    page_data = [
        {
            "source_id": "CONF-1001",
            "title": "Engineering Team Onboarding Guide",
            "content": "Welcome to the engineering team! This guide will help you get set up and productive in your first week.\n\n## Day 1: Setup\n- Request access to GitHub organization\n- Set up development environment (see Dev Setup Guide)\n- Join Slack channels: #engineering, #deployments, #incidents\n- Schedule 1:1 with your manager\n\n## Day 2-3: Codebase Familiarization\n- Clone main repositories\n- Run local development environment\n- Review architecture documentation\n- Complete first small bug fix or documentation update\n\n## Day 4-5: Team Integration\n- Attend daily standup\n- Shadow a code review\n- Pair program with a team member\n- Deploy your first change to staging\n\n## Resources\n- Architecture Overview: [link]\n- Code Style Guide: [link]\n- Deployment Process: [link]",
            "doc_metadata": {
                "type": "confluence_page",
                "space": "ENG",
                "space_name": "Engineering",
                "author": "sarah.chen@demo.com",
                "last_modified_by": "mike.johnson@demo.com",
                "version": 12,
                "labels": ["onboarding", "getting-started"]
            },
            "source_url": "https://demo.atlassian.net/wiki/spaces/ENG/pages/1001",
            "created_at": now - timedelta(days=90),
            "updated_at": now - timedelta(days=15)
        },
        {
            "source_id": "CONF-1002",
            "title": "REST API v2 Documentation",
            "content": "# API v2 Documentation\n\n## Authentication\nAll API requests require authentication using JWT tokens. Include the token in the Authorization header:\n```\nAuthorization: Bearer YOUR_TOKEN\n```\n\n## Endpoints\n\n### Users\n- `GET /api/v2/users` - List all users\n- `GET /api/v2/users/{id}` - Get user by ID\n- `POST /api/v2/users` - Create new user\n- `PUT /api/v2/users/{id}` - Update user\n- `DELETE /api/v2/users/{id}` - Delete user\n\n### Projects\n- `GET /api/v2/projects` - List all projects\n- `POST /api/v2/projects` - Create project\n\n## Rate Limiting\n- Authenticated: 100 requests/minute\n- Unauthenticated: 20 requests/minute\n\n## Error Codes\n- 400: Bad Request\n- 401: Unauthorized\n- 403: Forbidden\n- 404: Not Found\n- 429: Too Many Requests\n- 500: Internal Server Error",
            "doc_metadata": {
                "type": "confluence_page",
                "space": "ENG",
                "space_name": "Engineering",
                "author": "alex.kim@demo.com",
                "last_modified_by": "alex.kim@demo.com",
                "version": 8,
                "labels": ["api", "documentation", "v2"]
            },
            "source_url": "https://demo.atlassian.net/wiki/spaces/ENG/pages/1002",
            "created_at": now - timedelta(days=45),
            "updated_at": now - timedelta(days=4)
        },
        {
            "source_id": "CONF-1003",
            "title": "System Architecture Overview",
            "content": "# System Architecture\n\n## High-Level Architecture\nOur system follows a microservices architecture with the following components:\n\n### Frontend\n- React SPA with TypeScript\n- Vite for build tooling\n- TailwindCSS for styling\n- Deployed to Heroku\n\n### Backend\n- FastAPI (Python)\n- PostgreSQL database\n- Redis for caching and queues\n- Celery for background tasks\n\n### Infrastructure\n- Heroku for hosting\n- GitHub Actions for CI/CD\n- Weaviate for vector search\n- Sentry for error tracking\n\n## Data Flow\n1. User interacts with React frontend\n2. Frontend makes API calls to FastAPI backend\n3. Backend processes requests, queries database\n4. Background tasks handled by Celery workers\n5. Real-time updates via WebSocket connections\n\n## Security\n- JWT-based authentication\n- OAuth2 for third-party integrations\n- Rate limiting on all endpoints\n- HTTPS everywhere",
            "doc_metadata": {
                "type": "confluence_page",
                "space": "ENG",
                "space_name": "Engineering",
                "author": "sarah.chen@demo.com",
                "last_modified_by": "mike.johnson@demo.com",
                "version": 15,
                "labels": ["architecture", "overview", "system-design"]
            },
            "source_url": "https://demo.atlassian.net/wiki/spaces/ENG/pages/1003",
            "created_at": now - timedelta(days=120),
            "updated_at": now - timedelta(days=20)
        },
        {
            "source_id": "CONF-1004",
            "title": "Deployment Process and Guidelines",
            "content": "# Deployment Process\n\n## Staging Deployment\nStaging deploys automatically when code is merged to `main` branch.\n\n### Process\n1. Create PR from feature branch\n2. Pass all CI checks (tests, linting)\n3. Get code review approval\n4. Merge to main\n5. GitHub Actions automatically deploys to staging\n6. Verify changes in staging environment\n\n## Production Deployment\nProduction deploys require manual approval.\n\n### Process\n1. Verify staging deployment is stable\n2. Create release tag: `v1.2.3`\n3. GitHub Actions workflow pauses for approval\n4. On-call engineer approves deployment\n5. Automated deployment to production\n6. Monitor error rates and performance\n7. Rollback if issues detected\n\n## Rollback Procedure\nIf issues are detected after deployment:\n1. Immediately rollback to previous version\n2. Investigate root cause\n3. Create hotfix if needed\n4. Follow normal deployment process for fix\n\n## Deployment Schedule\n- Staging: Continuous (on merge)\n- Production: Tuesday/Thursday 10am-2pm PST\n- Emergency hotfixes: Anytime with approval",
            "doc_metadata": {
                "type": "confluence_page",
                "space": "ENG",
                "space_name": "Engineering",
                "author": "mike.johnson@demo.com",
                "last_modified_by": "sarah.chen@demo.com",
                "version": 6,
                "labels": ["deployment", "devops", "process"]
            },
            "source_url": "https://demo.atlassian.net/wiki/spaces/ENG/pages/1004",
            "created_at": now - timedelta(days=60),
            "updated_at": now - timedelta(days=10)
        },
        {
            "source_id": "CONF-1005",
            "title": "Code Review Best Practices",
            "content": "# Code Review Guidelines\n\n## For Authors\n- Keep PRs small and focused (< 400 lines)\n- Write clear PR descriptions\n- Add tests for new functionality\n- Update documentation\n- Self-review before requesting review\n- Respond to feedback promptly\n\n## For Reviewers\n- Review within 24 hours\n- Be constructive and respectful\n- Focus on logic, not style (use linters)\n- Ask questions, don't make demands\n- Approve when ready, don't nitpick\n\n## What to Look For\n- Correctness: Does the code do what it claims?\n- Tests: Are there adequate tests?\n- Security: Any security vulnerabilities?\n- Performance: Any performance concerns?\n- Maintainability: Is the code readable?\n\n## Review Checklist\n- [ ] Code follows style guide\n- [ ] Tests pass locally\n- [ ] No console.log or debug statements\n- [ ] Error handling is appropriate\n- [ ] Documentation is updated\n- [ ] No sensitive data in code\n\n## Approval Process\n- 1 approval required for small changes\n- 2 approvals required for large changes\n- Security team approval for auth changes",
            "doc_metadata": {
                "type": "confluence_page",
                "space": "ENG",
                "space_name": "Engineering",
                "author": "emma.wilson@demo.com",
                "last_modified_by": "emma.wilson@demo.com",
                "version": 4,
                "labels": ["code-review", "best-practices", "process"]
            },
            "source_url": "https://demo.atlassian.net/wiki/spaces/ENG/pages/1005",
            "created_at": now - timedelta(days=75),
            "updated_at": now - timedelta(days=30)
        },
        {
            "source_id": "CONF-1006",
            "title": "Incident Response Playbook",
            "content": "# Incident Response Playbook\n\n## Severity Levels\n\n### SEV-1 (Critical)\n- Complete service outage\n- Data loss or corruption\n- Security breach\n- Response time: Immediate\n\n### SEV-2 (High)\n- Partial service degradation\n- Affecting multiple users\n- Response time: 30 minutes\n\n### SEV-3 (Medium)\n- Minor issues\n- Workaround available\n- Response time: 4 hours\n\n## Response Process\n\n1. **Detect**: Alert triggered or user report\n2. **Assess**: Determine severity level\n3. **Notify**: Page on-call engineer\n4. **Investigate**: Identify root cause\n5. **Mitigate**: Implement fix or workaround\n6. **Communicate**: Update status page\n7. **Resolve**: Verify fix is working\n8. **Document**: Write post-mortem\n\n## Communication\n- Create #incident-YYYY-MM-DD channel\n- Post updates every 30 minutes\n- Update status page\n- Notify affected customers\n\n## Post-Mortem\nRequired for SEV-1 and SEV-2 incidents:\n- Timeline of events\n- Root cause analysis\n- Action items to prevent recurrence\n- Share with team within 48 hours",
            "doc_metadata": {
                "type": "confluence_page",
                "space": "ENG",
                "space_name": "Engineering",
                "author": "mike.johnson@demo.com",
                "last_modified_by": "sarah.chen@demo.com",
                "version": 9,
                "labels": ["incident", "on-call", "playbook"]
            },
            "source_url": "https://demo.atlassian.net/wiki/spaces/ENG/pages/1006",
            "created_at": now - timedelta(days=100),
            "updated_at": now - timedelta(days=25)
        },
        {
            "source_id": "CONF-1007",
            "title": "Testing Strategy and Guidelines",
            "content": "# Testing Strategy\n\n## Test Pyramid\n\n### Unit Tests (70%)\n- Test individual functions and classes\n- Fast execution (< 1 second)\n- No external dependencies\n- Run on every commit\n\n### Integration Tests (20%)\n- Test component interactions\n- Use test database\n- Mock external APIs\n- Run on PR creation\n\n### End-to-End Tests (10%)\n- Test complete user flows\n- Use staging environment\n- Run before production deploy\n\n## Coverage Requirements\n- Minimum 80% code coverage\n- 100% coverage for critical paths\n- All new code must have tests\n\n## Testing Tools\n- Frontend: Jest, React Testing Library\n- Backend: pytest, pytest-asyncio\n- E2E: Playwright\n- Coverage: coverage.py, Istanbul\n\n## Best Practices\n- Write tests before fixing bugs\n- Test edge cases and error conditions\n- Use descriptive test names\n- Keep tests independent\n- Avoid testing implementation details\n\n## Running Tests\n```bash\n# Backend\npytest tests/\n\n# Frontend\nnpm test\n\n# E2E\nnpm run test:e2e\n```",
            "doc_metadata": {
                "type": "confluence_page",
                "space": "ENG",
                "space_name": "Engineering",
                "author": "alex.kim@demo.com",
                "last_modified_by": "emma.wilson@demo.com",
                "version": 7,
                "labels": ["testing", "qa", "best-practices"]
            },
            "source_url": "https://demo.atlassian.net/wiki/spaces/ENG/pages/1007",
            "created_at": now - timedelta(days=80),
            "updated_at": now - timedelta(days=12)
        },
        {
            "source_id": "CONF-1008",
            "title": "Database Schema Documentation",
            "content": "# Database Schema\n\n## Core Tables\n\n### users\n- id (PK)\n- email (unique)\n- hashed_password\n- full_name\n- is_active\n- created_at, updated_at\n\n### brydges\n- id (PK)\n- user_id (FK → users)\n- brydge_type (github, jira, confluence, slack)\n- access_token\n- refresh_token\n- brydge_config (JSONB)\n- is_active\n- last_sync_at\n- created_at, updated_at\n\n### documents\n- id (PK)\n- brydge_id (FK → brydges)\n- source_id (external ID)\n- source_url\n- title\n- content (TEXT)\n- vector_id (Weaviate reference)\n- doc_metadata (JSONB)\n- created_at, updated_at\n\n### agent_executions\n- id (PK, UUID)\n- user_id (FK → users)\n- trigger_source\n- trigger_data (JSONB)\n- status\n- execution_plan (JSONB)\n- completed_at\n- created_at, updated_at\n\n## Indexes\n- users.email (unique)\n- brydges.user_id, brydge_type\n- documents.brydge_id, source_id\n- agent_executions.user_id, status\n\n## Relationships\n- User → Brydges (1:N)\n- Brydge → Documents (1:N)\n- User → AgentExecutions (1:N)\n\n## Migration Strategy\n- Use Alembic for schema changes\n- Always write reversible migrations\n- Test migrations on staging first\n- Backup database before production migration",
            "doc_metadata": {
                "type": "confluence_page",
                "space": "ENG",
                "space_name": "Engineering",
                "author": "sarah.chen@demo.com",
                "last_modified_by": "mike.johnson@demo.com",
                "version": 11,
                "labels": ["database", "schema", "documentation"]
            },
            "source_url": "https://demo.atlassian.net/wiki/spaces/ENG/pages/1008",
            "created_at": now - timedelta(days=110),
            "updated_at": now - timedelta(days=5)
        }
    ]
    
    # Process each page individually
    for page_info in page_data:
        # Check if page already exists
        existing_page = db.query(Document).filter(
            Document.brydge_id == brydge_id,
            Document.source_id == page_info["source_id"]
        ).first()
        
        if existing_page:
            skipped_count += 1
            continue
        
        # Create new page
        page = Document(
            brydge_id=brydge_id,
            source_id=page_info["source_id"],
            title=page_info["title"],
            content=page_info["content"],
            doc_metadata=page_info["doc_metadata"],
            source_url=page_info["source_url"],
            created_at=page_info["created_at"],
            updated_at=page_info["updated_at"]
        )
        db.add(page)
        created_count += 1
    
    db.commit()
    print(f"Confluence pages: {created_count} created, {skipped_count} skipped")
    return []


def seed_demo_data():
    """Main function to seed demo data"""
    print("Starting demo data seeding...")
    
    # Create database session
    db = SessionLocal()
    
    try:
        # Get or create demo user
        demo_user = get_or_create_demo_user(db)
        
        # Create demo brydges
        jira_brydge, confluence_brydge = create_demo_brydges(db, demo_user.id)
        
        # Create Jira tickets
        jira_tickets = create_jira_tickets(db, jira_brydge.id)
        
        # Create Confluence pages
        confluence_pages = create_confluence_pages(db, confluence_brydge.id)
        
        print(f"\n✅ Demo data seeding completed successfully!")
        print(f"📊 Created Jira tickets and Confluence pages for demo user")
        print(f"👤 Demo user: demo@brydge.ai (password: demo123)")
        
    except Exception as e:
        print(f"❌ Error seeding demo data: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
