from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
import asyncio
import uuid
from datetime import datetime
from app.models.agent_step import AgentStep
from app.models.approval_gate import ApprovalGate
from app.api.websocket import manager, create_approval_message


async def create_approval_gate(execution_id: str, db: Session, agent_name: str, gate_type: str, preview_data: Dict[str, Any]) -> ApprovalGate:
    """
    Create an approval gate for a specific action requiring human approval.

    Args:
        execution_id: The agent execution ID
        db: Database session
        agent_name: Name of the agent requesting approval
        gate_type: Type of approval (e.g., 'pr_creation', 'code_change', 'slack_message', 'doc_update')
        preview_data: Data to preview (e.g., diff, PR details, message content)

    Returns:
        Created ApprovalGate instance
    """
    # Create AgentStep for approval
    step = AgentStep(
        id=str(uuid.uuid4()),
        execution_id=execution_id,
        agent_name=agent_name,
        step_type="approval",
        content={"gate_type": gate_type, "preview_data": preview_data},
        status="pending"
    )
    
    # Save step to database
    db.add(step)
    db.commit()
    db.refresh(step)
    
    # Create ApprovalGate
    gate = ApprovalGate(
        id=str(uuid.uuid4()),
        step_id=step.id,
        gate_type=gate_type,
        preview_data=preview_data,
        status="pending"
    )
    
    # Save gate to database
    db.add(gate)
    db.commit()
    db.refresh(gate)
    
    # Stream approval message via WebSocket
    await manager.send_message(
        execution_id,
        create_approval_message(
            gate.id,
            gate.gate_type,
            preview_data,
            step.id
        )
    )
    
    return gate


async def wait_for_approval(gate_id: str, db: Session, timeout: int = 1800) -> bool:
    """
    Wait for user approval or rejection of an approval gate.

    Args:
        gate_id: The approval gate ID
        db: Database session
        timeout: Timeout in seconds (default: 1800 = 30 minutes)

    Returns:
        True if approved, False if rejected or timeout
    """
    poll_interval = 2  # 2 seconds
    elapsed = 0
    
    # Check if we're in test environment (auto-approve mode)
    import os
    is_test_mode = os.getenv("TEST_MODE") == "true"
    
    while elapsed < timeout:
        # Query ApprovalGate by gate_id - always fetch fresh from DB
        db.expire_all()  # Expire all cached objects
        gate = db.query(ApprovalGate).filter(ApprovalGate.id == gate_id).first()
        
        if not gate:
            # Gate not found, treat as rejection
            return False
        
        # Auto-approve in test mode
        if is_test_mode and gate.status == "pending":
            print(f"\n🔓 [TEST MODE] Auto-approving gate: {gate.id}")
            gate.status = "approved"
            gate.approved_at = datetime.utcnow()
            db.commit()
            db.refresh(gate)
            print(f"✅ [TEST MODE] Approved gate: {gate.id}")
        
        if gate.status == "approved":
            # Update linked AgentStep status
            step = db.query(AgentStep).filter(AgentStep.id == gate.step_id).first()
            if step:
                step.status = "completed"
                db.commit()
            return True
        elif gate.status == "rejected":
            # Update linked AgentStep status
            step = db.query(AgentStep).filter(AgentStep.id == gate.step_id).first()
            if step:
                step.status = "failed"
                db.commit()
            return False
        elif gate.status in ["expired", "cancelled"]:
            # Update linked AgentStep status
            step = db.query(AgentStep).filter(AgentStep.id == gate.step_id).first()
            if step:
                step.status = "failed"
                db.commit()
            return False
        
        # Sleep before next check
        await asyncio.sleep(poll_interval)
        elapsed += poll_interval
    
    # Timeout reached (moved outside while loop)
    gate = db.query(ApprovalGate).filter(ApprovalGate.id == gate_id).first()
    if gate:
        gate.status = "expired"
        step = db.query(AgentStep).filter(AgentStep.id == gate.step_id).first()
        if step:
            step.status = "failed"
        db.commit()
    
    return False


def approve_gate(gate_id: str, db: Session, user_id: int) -> ApprovalGate:
    """
    Approve an approval gate.

    Args:
        gate_id: The approval gate ID
        db: Database session
        user_id: ID of user approving the gate

    Returns:
        Updated ApprovalGate instance

    Raises:
        ValueError: If gate not found or already processed
    """
    # Query ApprovalGate by gate_id
    gate = db.query(ApprovalGate).filter(ApprovalGate.id == gate_id).first()
    
    if not gate:
        raise ValueError("Approval gate not found")
    
    if gate.status != "pending":
        raise ValueError("Approval gate already processed")
    
    # Update gate status
    gate.status = "approved"
    gate.approved_at = datetime.utcnow()
    gate.approved_by = user_id
    
    # Commit to database
    db.commit()
    db.refresh(gate)
    
    return gate


def reject_gate(gate_id: str, db: Session, user_id: int) -> ApprovalGate:
    """
    Reject an approval gate.

    Args:
        gate_id: The approval gate ID
        db: Database session
        user_id: ID of user rejecting the gate

    Returns:
        Updated ApprovalGate instance

    Raises:
        ValueError: If gate not found or already processed
    """
    # Query ApprovalGate by gate_id
    gate = db.query(ApprovalGate).filter(ApprovalGate.id == gate_id).first()
    
    if not gate:
        raise ValueError("Approval gate not found")
    
    if gate.status != "pending":
        raise ValueError("Approval gate already processed")
    
    # Update gate status
    gate.status = "rejected"
    gate.approved_at = datetime.utcnow()
    gate.approved_by = user_id
    
    # Commit to database
    db.commit()
    db.refresh(gate)
    
    return gate
