# FLOW — AI Engineering Workflow Orchestration

**Engineering workflows. Orchestrated by AI.**

FLOW connects your engineering tools, coordinates intelligent AI agents, and moves engineering work forward — all through one unified platform backed by **Supabase** (PostgreSQL, Auth, and Realtime) and **FastAPI**.

---

## Key Features

- **Unified Engineering Dashboard**: View active integrations, indexed knowledge counts, workflow digests, prioritized action items, and live agent execution status in one place.
- **Slack & Jira Integrations**: Connect Slack, Jira, GitHub, and Confluence via OAuth to ingest channel threads, sprint issues, pull requests, and engineering docs.
- **AI Agent Console & Chat**: Coordinate specialized orchestrator, triage, and context agents with multi-session history and source citations.
- **Semantic Knowledge Search**: Search across connected engineering tools with source filtering and AI-synthesized overviews.
- **Supabase Integration**:
  - **PostgreSQL**: Automatic SSL-enabled connection support for Supabase Postgres (`DATABASE_URL`).
  - **Auth**: Session synchronization with `@supabase/supabase-js` alongside FastAPI JWT authentication.
  - **Realtime**: Live Postgres change subscriptions for integrations and agent execution updates.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS v4, Lucide Icons, `@supabase/supabase-js` |
| **Backend** | Python, FastAPI, SQLAlchemy, Alembic, Celery, Redis, Weaviate |
| **Database & Realtime** | Supabase PostgreSQL, Supabase Auth, Supabase Realtime |
| **Integrations** | Slack, Jira, GitHub, Confluence (OAuth 2.0 + REST/Webhook sync) |

---

## Project Structure

```text
├── alembic/                 # Database migrations
├── backend/                 # FastAPI application, agents, OAuth & sync services
│   ├── app/
│   │   ├── agents/          # Orchestrator, GitHub, Jira, Slack, Confluence agents
│   │   ├── api/             # Auth, integrations, chat, query, OAuth & WebSocket routes
│   │   ├── db/              # SQLAlchemy engine & session management (Supabase SSL ready)
│   │   └── services/        # Background sync & RAG services
│   └── static/              # Production frontend build output
├── frontend-v2/             # React + TypeScript + Vite web application
│   ├── src/
│   │   ├── components/      # AppShell, BrandIcons, Message, ProtectedRoute
│   │   ├── contexts/        # AuthContext (FastAPI + Supabase), DarkModeContext
│   │   ├── lib/             # api.ts, supabase.ts
│   │   └── pages/           # LandingPage, DashboardPage, BrydgesPage, ChatPage, SearchPage, SettingsPage, LoginPage
└── .env.example             # Environment variable template
```

---

## Getting Started

### 1. Configure Environment Variables

Copy `.env.example` and `frontend-v2/.env.example` to `.env` and fill in your Supabase and OAuth credentials:

```env
# Backend (.env)
DATABASE_URL=postgresql://postgres:<password>@db.<project-ref>.supabase.co:5432/postgres?sslmode=require
SECRET_KEY=your-secret-key

# Frontend (frontend-v2/.env)
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://<project-ref>.supabase.co
VITE_SUPABASE_ANON_KEY=<your-supabase-anon-key>
```

### 2. Run the Frontend

```bash
cd frontend-v2
npm install
npm run dev
```

To build the production bundle into `backend/static`:

```bash
cd frontend-v2
npm run build
```

### 3. Run the Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

---

## Deploying Backend on Render

This repository includes a [`render.yaml`](./render.yaml) Blueprint. You can deploy via **New → Blueprint** on Render, or configure a **Web Service** manually with:

- **Runtime**: `Python 3`
- **Root Directory**: `backend`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/health`

> **Supabase on Render Tip:** Render Web Services use IPv4 by default. In your Supabase Dashboard (**Connect → Connection String → Method: Session Pooler**), copy the **IPv4 Session Pooler URI** (`aws-0-<region>.pooler.supabase.com:5432`) for `DATABASE_URL`.

