from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
import uuid
from datetime import datetime
from app.models.agent_execution import AgentExecution
from app.models.agent_step import AgentStep
from app.api.websocket import manager, create_thought_message, create_action_message, create_error_message


class BaseAgent(ABC):
    def __init__(self, execution_id: str, db: Session, user_id: int):
        self.execution_id = execution_id
        self.db = db
        self.user_id = user_id

    @abstractmethod
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Each agent must implement this method to perform its specific task.
        The context parameter contains inputs from the orchestrator,
        and the return value contains the agent's results.
        """
        pass

    async def stream_thought(self, thought: str) -> str:
        """
        Stream a thought to the WebSocket and save it to the database.
        Returns the step_id for reference.
        """
        # Create a new AgentStep record
        step = AgentStep(
            id=str(uuid.uuid4()),
            execution_id=self.execution_id,
            agent_name=self.__class__.__name__,
            step_type="thought",
            content={"content": thought},
            status="completed"
        )
        
        # Save to database
        self.db.add(step)
        self.db.commit()
        
        # Print to stdout in test mode
        import os
        if os.getenv("TEST_MODE") == "true":
            print(f"💭 [{self.__class__.__name__}] {thought}", flush=True)
        
        # Create and stream thought message
        message = create_thought_message(self.__class__.__name__, thought, step.id)
        await manager.send_message(self.execution_id, message)
        
        return step.id

    async def stream_action(self, action: str, details: Dict[str, Any]) -> str:
        """
        Stream an action to the WebSocket and save it to the database.
        Returns the step_id for reference.
        """
        # Create a new AgentStep record
        step = AgentStep(
            id=str(uuid.uuid4()),
            execution_id=self.execution_id,
            agent_name=self.__class__.__name__,
            step_type="action",
            content={"action": action, "details": details},
            status="in_progress"
        )
        
        # Save to database
        self.db.add(step)
        self.db.commit()
        
        # Print to stdout in test mode
        import os
        if os.getenv("TEST_MODE") == "true":
            print(f"⚡ [{self.__class__.__name__}] Action: {action}", flush=True)
        
        # Create and stream action message
        message = create_action_message(self.__class__.__name__, action, details, step.id)
        await manager.send_message(self.execution_id, message)
        
        return step.id

    async def complete_action(self, step_id: str, result: Dict[str, Any]):
        """
        Mark an action as completed and stream the result.
        """
        # Query the AgentStep by step_id
        step = self.db.query(AgentStep).filter(AgentStep.id == step_id).first()
        if step:
            # Update status and merge result into content
            step.status = "completed"
            step.content.update({"result": result})
            self.db.commit()
            
            # Stream completion message with separated details and result
            message = {
                "type": "action_completed",
                "agent_name": self.__class__.__name__,
                "action": step.content.get("action", ""),
                "details": step.content.get("details", {}),
                "result": result,
                "step_id": step.id,
                "timestamp": datetime.utcnow().isoformat()
            }
            await manager.send_message(self.execution_id, message)

    async def fail_action(self, step_id: str, error: str):
        """
        Mark an action as failed and stream the error.
        """
        # Query the AgentStep by step_id
        step = self.db.query(AgentStep).filter(AgentStep.id == step_id).first()
        if step:
            # Update status and add error to content
            step.status = "failed"
            step.content.update({"error": error})
            self.db.commit()
            
            # Stream error message
            message = create_error_message(error, {"step_id": step_id})
            await manager.send_message(self.execution_id, message)

    @property
    def name(self) -> str:
        """Return the class name for logging and identification."""
        return self.__class__.__name__
