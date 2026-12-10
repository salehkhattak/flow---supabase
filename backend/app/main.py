# FastAPI app entry
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy import text
import logging
import os

from app.config import settings
from app.api import auth, brydges, query, chat, websocket
from app.api.oauth_unified import router as oauth_router
from app.middleware.websocket_auth import WebSocketAuthASGIMiddleware
from app.db.database import engine, Base
from app.models.user import User  # noqa: F401
from app.models.brydge import Brydge  # noqa: F401
from app.models.document import Document  # noqa: F401
from app.models.chat import ChatSession, ChatMessage  # noqa: F401
from app.models.agent_execution import AgentExecution  # noqa: F401
from app.models.agent_step import AgentStep  # noqa: F401
from app.models.approval_gate import ApprovalGate  # noqa: F401

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure SQLAlchemy tables exist on startup (safe no-op when already migrated)."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables verified successfully.")
    except Exception as exc:
        logger.warning(f"Database initialization skipped during startup: {exc}")
    yield


app = FastAPI(
    title="FLOW",
    description="AI-powered engineering workflow orchestration platform",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# WebSocket authentication middleware
app.add_middleware(WebSocketAuthASGIMiddleware)

# Build dynamic CORS allowlist from settings + FRONTEND_URL / BACKEND_URL / RENDER_EXTERNAL_URL
allowed_origins = list(
    dict.fromkeys(
        [
            *settings.CORS_ORIGINS,
            settings.FRONTEND_URL.rstrip("/"),
            settings.BACKEND_URL.rstrip("/"),
            os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/"),
        ]
    )
)
allowed_origins = [origin for origin in allowed_origins if origin]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.(onrender\.com|vercel\.app|netlify\.app)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files (for bundled frontend when served from backend)
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
assets_dir = os.path.join(static_dir, "assets")
if os.path.exists(assets_dir):
    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(brydges.router, prefix="/api/brydges", tags=["Integrations"])
app.include_router(query.router, prefix="/api/query", tags=["Query & Search"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat & Conversations"])
app.include_router(oauth_router, prefix="/api/oauth", tags=["OAuth"])
app.include_router(websocket.router, prefix="/ws", tags=["WebSocket"])


@app.get("/health")
async def health_check():
    """Render health check endpoint."""
    db_status = "connected"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_status = "unreachable"

    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "database": db_status,
    }


@app.get("/")
async def root():
    """Serve frontend if built, otherwise return API status JSON."""
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)

    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": "2.0.0",
        "docs": "/docs",
    }


@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    """Serve SPA index.html for non-API routes when static bundle is present."""
    reserved_prefixes = ("api/", "ws/", "docs", "redoc", "openapi.json", "health")
    if full_path.startswith(reserved_prefixes):
        raise HTTPException(status_code=404, detail="Not Found")

    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)

    raise HTTPException(status_code=404, detail="Not Found")


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
