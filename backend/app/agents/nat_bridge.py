from nat.agent.base import BaseAgent as NATBaseAgent
from nat.cli.register_workflow import register_function
from nat.profiler.decorators.function_tracking import track_function
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.agents.base import BaseAgent
from app.config import settings


class NATBridgeAgent(NATBaseAgent):
    """Bridge between NAT Agent and custom BaseAgent infrastructure."""
    
    def __init__(self, execution_id: str, db: Session, user_id: int, name: str):
        # Initialize NAT Agent
        super().__init__(
            name=name,
            model=settings.NVIDIA_MODEL,
            api_key=settings.NVIDIA_API_KEY,
            base_url=settings.NVIDIA_BASE_URL
        )
        
        # Store custom agent attributes
        self.execution_id = execution_id
        self.db = db
        self.user_id = user_id
        
        # Create a custom BaseAgent instance for database/WebSocket operations
        self._base_agent = BaseAgent.__new__(BaseAgent)
        self._base_agent.execution_id = execution_id
        self._base_agent.db = db
        self._base_agent.user_id = user_id
    
    async def stream_thought(self, thought: str) -> str:
        """Delegate to custom BaseAgent for database/WebSocket streaming."""
        return await self._base_agent.stream_thought(thought)
    
    async def stream_action(self, action: str, details: Dict[str, Any]) -> str:
        """Delegate to custom BaseAgent."""
        return await self._base_agent.stream_action(action, details)
    
    async def complete_action(self, step_id: str, result: Dict[str, Any]):
        """Delegate to custom BaseAgent."""
        await self._base_agent.complete_action(step_id, result)
    
    async def fail_action(self, step_id: str, error: str):
        """Delegate to custom BaseAgent."""
        await self._base_agent.fail_action(step_id, error)
