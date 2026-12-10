# FLOW — Render & Supabase Deployment Guide

## 1. Deploy Backend on Render

Use [`render.yaml`](./render.yaml) (**New → Blueprint**) or create a **Web Service**:

- **Runtime**: `Python 3`
- **Root Directory**: `backend`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/health`

## 2. Render Environment Variables

```env
PYTHON_VERSION=3.11.9
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=put-any-random-32-char-secret-here

# Supabase (IPv4 Session Pooler URI)
DATABASE_URL=postgresql://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require

# URLs
FRONTEND_URL=https://your-frontend-url.vercel.app
BACKEND_URL=https://your-render-service.onrender.com

# AI Key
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

## 3. Deploy Frontend (`frontend-v2`)

Set these environment variables on Vercel / Netlify:

```env
VITE_API_URL=https://your-render-service.onrender.com
VITE_SUPABASE_URL=https://<project-ref>.supabase.co
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
```
