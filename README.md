# FLOW — AI Engineering Workflow Orchestration

**Engineering workflows. Orchestrated by AI.**

FLOW connects **Slack, Jira, and GitHub** agents on top of **Supabase** (PostgreSQL, Auth, and Realtime) and **FastAPI** — moving engineering work forward without Redis overhead.

---

## Key Features

- **Unified Engineering Dashboard**: Monitor Slack, Jira, and GitHub connection status, workflow digests, prioritized action items, and live AI agent execution status.
- **Slack, Jira & GitHub Agents**: OAuth-backed integrations that synchronize channel threads, sprint issues, and pull requests.
- **AI Agent Console & Chat**: Orchestrator, Slack, Jira, and GitHub agents with multi-session history and source citations.
- **Supabase Core**:
  - **PostgreSQL**: Automatic SSL-enabled connection support (`DATABASE_URL`).
  - **Auth**: Session sync via `@supabase/supabase-js` alongside FastAPI JWT authentication.
  - **Realtime**: Live Postgres table subscriptions for integrations and agent executions.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS v4, Lucide Icons, `@supabase/supabase-js` |
| **Backend** | Python 3.11, FastAPI, Uvicorn, SQLAlchemy, Alembic |
| **Database & Realtime** | Supabase PostgreSQL, Supabase Auth, Supabase Realtime |
| **Connected Agents** | Slack, Jira, GitHub |

---

## Deploying Backend on Render

Use [`render.yaml`](./render.yaml) (**New → Blueprint**) or create a **Web Service** on Render:

- **Runtime**: `Python 3`
- **Root Directory**: `backend`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/health`

### Render Environment Variables

| Key | Value |
| :--- | :--- |
| `PYTHON_VERSION` | `3.11.9` |
| `ENVIRONMENT` | `production` |
| `DEBUG` | `false` |
| `SECRET_KEY` | Any strong 32+ character secret string |
| `DATABASE_URL` | Supabase **IPv4 Session Pooler** URI (`postgresql://postgres.<ref>:<pass>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require`) |
| `FRONTEND_URL` | Deployed frontend URL (e.g. `https://your-app.vercel.app`) |
| `BACKEND_URL` | Render backend URL (e.g. `https://flow-backend.onrender.com`) |
| `LLM_PROVIDER` | `nvidia` *(or `openai`)* |
| `NVIDIA_API_KEY` | Your NVIDIA NIM API key *(or set `OPENAI_API_KEY`)* |
| `SLACK_CLIENT_ID` | Slack App Client ID |
| `SLACK_CLIENT_SECRET` | Slack App Client Secret |
| `SLACK_SIGNING_SECRET` | Slack App Signing Secret |
| `JIRA_CLIENT_ID` | Atlassian 3LO App Client ID |
| `JIRA_CLIENT_SECRET` | Atlassian 3LO App Client Secret |
| `GITHUB_CLIENT_ID` | GitHub OAuth App Client ID |
| `GITHUB_CLIENT_SECRET` | GitHub OAuth App Client Secret |

---

## Local Development

```bash
# Frontend
cd frontend-v2
npm install
npm run dev

# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
