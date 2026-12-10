# FLOW Backend

FastAPI backend for **FLOW — AI Engineering Workflow Orchestration**, coordinating **Slack, Jira, and GitHub** agents backed by **Supabase PostgreSQL**.

## Run Locally

```bash
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

## Deploy on Render

- **Root Directory**: `backend`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/health`
