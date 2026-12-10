from fastapi import WebSocket, WebSocketDisconnect, APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.config import settings
from app.models.user import User
from app.models.agent_execution import AgentExecution
from app.models.agent_step import AgentStep
from datetime import datetime
import json
import asyncio
from typing import Dict, List

router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
        self.user_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, execution_id: str, user_id: int):
        # Check connection limit per execution
        if execution_id in self.active_connections:
            if len(self.active_connections[execution_id]) >= settings.WEBSOCKET_MAX_CONNECTIONS_PER_EXECUTION:
                await websocket.close(code=1008, reason="Too many connections for this execution")
                return
        
        await websocket.accept()
        if execution_id not in self.active_connections:
            self.active_connections[execution_id] = []
        self.active_connections[execution_id].append(websocket)
        
        # Register user connection
        if user_id not in self.user_connections:
            self.user_connections[user_id] = []
        self.user_connections[user_id].append(websocket)

    async def disconnect(self, websocket: WebSocket, execution_id: str, user_id: int = None):
        # Close WebSocket if not already closed
        try:
            await websocket.close(code=1000)
        except (RuntimeError, WebSocketDisconnect):
            pass  # Already closed
        
        # Remove from execution connections
        if execution_id in self.active_connections:
            if websocket in self.active_connections[execution_id]:
                self.active_connections[execution_id].remove(websocket)
            if not self.active_connections[execution_id]:
                del self.active_connections[execution_id]
        
        # Remove from user connections
        if user_id and user_id in self.user_connections:
            if websocket in self.user_connections[user_id]:
                self.user_connections[user_id].remove(websocket)
            if not self.user_connections[user_id]:
                del self.user_connections[user_id]

    async def send_message(self, execution_id: str, message: dict):
        if execution_id in self.active_connections:
            disconnected = []
            for websocket in self.active_connections[execution_id]:
                try:
                    await websocket.send_text(json.dumps(message))
                except:
                    disconnected.append(websocket)
            
            # Clean up disconnected clients
            for websocket in disconnected:
                # Find user_id for this websocket
                user_id = None
                for uid, connections in self.user_connections.items():
                    if websocket in connections:
                        user_id = uid
                        break
                await self.disconnect(websocket, execution_id, user_id)

    async def broadcast_to_user(self, user_id: int, message: dict):
        # Broadcast to all connections for a specific user
        if user_id in self.user_connections:
            disconnected = []
            for websocket in self.user_connections[user_id]:
                try:
                    await websocket.send_text(json.dumps(message))
                except:
                    disconnected.append(websocket)
            
            # Clean up disconnected clients
            for websocket in disconnected:
                # Find execution_id for this websocket
                for exec_id, connections in self.active_connections.items():
                    if websocket in connections:
                        await self.disconnect(websocket, exec_id, user_id)
                        break

manager = ConnectionManager()

def create_thought_message(agent_name: str, content: str, step_id: str = None) -> dict:
    return {
        "type": "thought",
        "agent_name": agent_name,
        "content": content,
        "step_id": step_id,
        "timestamp": datetime.utcnow().isoformat()
    }

def create_action_message(agent_name: str, action: str, details: dict, step_id: str = None) -> dict:
    return {
        "type": "action",
        "agent_name": agent_name,
        "action": action,
        "details": details,
        "step_id": step_id,
        "timestamp": datetime.utcnow().isoformat()
    }

def create_approval_message(gate_id: str, gate_type: str, preview_data: dict, step_id: str) -> dict:
    return {
        "type": "approval_required",
        "gate_id": gate_id,
        "gate_type": gate_type,
        "preview_data": preview_data,
        "step_id": step_id,
        "timestamp": datetime.utcnow().isoformat()
    }

def create_status_message(status: str, message: str) -> dict:
    return {
        "type": "status",
        "status": status,
        "message": message,
        "timestamp": datetime.utcnow().isoformat()
    }

def create_error_message(error: str, details: dict = None) -> dict:
    return {
        "type": "error",
        "error": error,
        "details": details or {},
        "timestamp": datetime.utcnow().isoformat()
    }

@router.websocket("/agent/{execution_id}")
async def agent_execution_websocket(
    websocket: WebSocket, 
    execution_id: str, 
    db: Session = Depends(get_db)
):
    try:
        # Get authenticated user from middleware
        user = websocket.state.user
        
        # Verify execution ownership
        execution = db.query(AgentExecution).filter(
            AgentExecution.id == execution_id,
            AgentExecution.user_id == user.id
        ).first()
        
        if not execution:
            await websocket.close(code=1008, reason="Execution not found or access denied")
            return
        
        # Register connection
        await manager.connect(websocket, execution_id, user.id)
        
        # Send initial state - existing steps
        existing_steps = db.query(AgentStep).filter(
            AgentStep.execution_id == execution_id
        ).order_by(AgentStep.created_at).all()
        
        for step in existing_steps:
            try:
                # Normalize content to ensure it's a dict
                content = step.content or {}
                if not isinstance(content, dict):
                    content = {"content": str(content)}
                
                if step.step_type == "thought":
                    message = create_thought_message(
                        step.agent_name, 
                        content.get("content", ""), 
                        step.id
                    )
                elif step.step_type == "action":
                    message = create_action_message(
                        step.agent_name,
                        content.get("action", ""),
                        content.get("details", {}),
                        step.id
                    )
                else:
                    message = {
                        "type": step.step_type,
                        "agent_name": step.agent_name,
                        "content": content,
                        "step_id": step.id,
                        "timestamp": step.created_at.isoformat()
                    }
                
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                # Continue replay even if one step is malformed
                error_message = create_error_message(f"Failed to replay step {step.id}: {str(e)}")
                await websocket.send_text(json.dumps(error_message))
        
        # Send current execution status
        status_message = create_status_message(execution.status, f"Execution {execution.status}")
        await websocket.send_text(json.dumps(status_message))
        
        # Keep connection alive and handle incoming messages
        try:
            while True:
                # Listen for incoming messages (for future bidirectional communication)
                data = await websocket.receive_text()
                # For now, just echo back - can be extended for approval responses
                await websocket.send_text(json.dumps({
                    "type": "echo",
                    "message": "Message received",
                    "data": data,
                    "timestamp": datetime.utcnow().isoformat()
                }))
        except WebSocketDisconnect:
            pass
            
    except HTTPException as e:
        await websocket.close(code=1008, reason=str(e.detail))
    except Exception as e:
        await websocket.close(code=1011, reason="Internal server error")
    finally:
        # Clean up connection
        user_id = getattr(websocket.state, 'user', None)
        if user_id:
            await manager.disconnect(websocket, execution_id, user_id.id)
        else:
            await manager.disconnect(websocket, execution_id)