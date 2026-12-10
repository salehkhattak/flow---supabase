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

#### Quick Copy-Paste `.env` for Render

```env
PYTHON_VERSION=3.11.9
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=put-any-random-32-char-secret-here

# Supabase (Copy IPv4 Session Pooler URI from Supabase -> Connect -> Session Pooler)
DATABASE_URL=postgresql://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require

# URLs
FRONTEND_URL=https://your-frontend-url.vercel.app
BACKEND_URL=https://your-render-service.onrender.com

# AI Key ("nvidia" with NVIDIA_API_KEY, or "openai" with OPENAI_API_KEY)
LLM_PROVIDER=nvidia
NVIDIA_API_KEY=your_nvidia_key

# Slack, Jira & GitHub Agents
SLACK_CLIENT_ID=your_slack_client_id
SLACK_CLIENT_SECRET=your_slack_client_secret
SLACK_SIGNING_SECRET=your_slack_signing_secret
JIRA_CLIENT_ID=your_jira_client_id
JIRA_CLIENT_SECRET=your_jira_client_secret
GITHUB_CLIENT_ID=your_github_client_id
GITHUB_CLIENT_SECRET=your_github_client_secret
```

#### Frontend Environment Variables (`frontend-v2/.env` or Vercel)

```env
VITE_API_URL=https://your-render-service.onrender.com
VITE_SUPABASE_URL=https://<project-ref>.supabase.co
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
```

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

13:25:01.943 
13:25:01.946 
(!) Some chunks are larger than 500 kB after minification. Consider:
13:25:01.947 
- Using dynamic import() to code-split the application
13:25:01.947 
- Use build.rollupOptions.output.manualChunks to improve chunking: https://rollupjs.org/configuration-options/#output-manualchunks
13:25:01.947 
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
13:25:02.049 
Error: [STATIC_BUILD_NO_OUT_DIR] No Output Directory named "dist" found after the Build completed. Configure the Output Directory in your Project Settings. Alternatively, configure vercel.json#outputDirectory.
13:25:02.050 
Learn More: https://vercel.link/missing-public-directory
