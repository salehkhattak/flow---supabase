# FastAPI app entry
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os
from app.config import settings
from app.api import auth, brydges, query, chat, websocket
# from app.api import mcp_server  # Temporarily disabled for deployment
from app.api.oauth_unified import router as oauth_router
from app.middleware.websocket_auth import WebSocketAuthASGIMiddleware
from app.db.database import engine
from app.models import base
from app.models.chat import ChatSession, ChatMessage  # Import chat models to ensure tables are created
from app.models.agent_execution import AgentExecution
from app.models.agent_step import AgentStep
from app.models.approval_gate import ApprovalGate

# Note: Database tables are created via Alembic migrations
# Run: alembic upgrade head

app = FastAPI(
    title="Brydge",
    description="AI-powered knowledge orchestration for engineering teams",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# WebSocket authentication middleware
app.add_middleware(WebSocketAuthASGIMiddleware)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS + [
        "http://localhost:8501",  # Streamlit
        "http://localhost:5173",  # Vite React
        "http://localhost:3000",  # Next.js (if you switch later)
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files (for frontend)
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
assets_dir = os.path.join(static_dir, "assets")
if os.path.exists(assets_dir):
    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(brydges.router, prefix="/api/brydges", tags=["Brydges"])
app.include_router(query.router, prefix="/api/query", tags=["Query & Search"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat & Conversations"])
app.include_router(oauth_router, prefix="/api/oauth", tags=["OAuth"])
app.include_router(websocket.router, prefix="/ws", tags=["WebSocket"])
# app.include_router(mcp_server.router, prefix="/api/mcp", tags=["MCP Server"])  # Temporarily disabled


@app.get("/")
async def root():
    """Serve frontend or health check"""
    # Check if we're in production with static files
    static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
    index_file = os.path.join(static_dir, "index.html")
    
    if os.path.exists(index_file):
        return FileResponse(index_file)
    
    # Fallback to health check for development
    return {
        "status": "healthy",
        "app": "AI Knowledge Orchestration Platform",
        "version": "0.1.0",
    }


@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    """Serve frontend for all non-API routes (SPA routing)"""
    # Don't serve frontend for API routes
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")
    
    # Check if we're in production with static files
    static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
    index_file = os.path.join(static_dir, "index.html")
    
    if os.path.exists(index_file):
        return FileResponse(index_file)
    
    # Fallback for development
    raise HTTPException(status_code=404, detail="Not Found")


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "database": "connected",  # TODO: Add actual DB health check
        "vector_db": "connected",  # TODO: Add actual Weaviate health check
        "redis": "connected",  # TODO: Add actual Redis health check
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)