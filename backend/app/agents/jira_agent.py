from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.agents.base import BaseAgent
from app.models.brydge import Brydge
from app.models.document import Document
from datetime import datetime


class JiraAgent(BaseAgent):
    def __init__(self, execution_id: str, db: Session, user_id: int):
        super().__init__(execution_id, db, user_id)
        
        # Query for user's Jira brydge
        self.brydge = db.query(Brydge).filter(
            Brydge.user_id == user_id,
            Brydge.brydge_type == "jira",
            Brydge.is_active == True
        ).first()
        
        if not self.brydge:
            raise ValueError("No active Jira brydge found for user. Please connect your Jira account first.")
        
        self.brydge_id = self.brydge.id

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        action = context.get("action")
        
        if action == "fetch_ticket":
            return await self.fetch_ticket(context)
        elif action == "get_related_tickets":
            return await self.get_related_tickets(context)
        elif action == "get_assignee_history":
            return await self.get_assignee_history(context)
        else:
            await self.stream_thought(f"Unknown action: {action}")
            raise ValueError(f"Unknown action: {action}")

    async def fetch_ticket(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fetch a specific Jira ticket by ID.

        Args:
            context: Dictionary containing:
                - ticket_id (str): Jira ticket ID (e.g., 'DEMO-101')

        Returns:
            Dictionary with ticket details including status, priority, assignee, description, and metadata.
        """
        await self.stream_thought("Fetching Jira ticket...")
        
        ticket_id = context.get("ticket_id")
        if not ticket_id:
            raise ValueError("ticket_id is required")
        
        step_id = await self.stream_action("fetch_ticket", {"ticket_id": ticket_id})
        
        try:
            # Query document by brydge_id and source_id
            document = self.db.query(Document).filter(
                Document.brydge_id == self.brydge_id,
                Document.source_id == ticket_id
            ).first()
            
            if not document:
                raise ValueError(f"Ticket {ticket_id} not found")
            
            # Verify it's a Jira ticket
            if document.doc_metadata.get("type") != "jira_ticket":
                raise ValueError(f"Document {ticket_id} is not a Jira ticket")
            
            await self.stream_thought(f"Found ticket {ticket_id}: {document.title}")
            
            # Build structured result
            result = {
                "ticket_id": ticket_id,
                "title": document.title,
                "description": document.content,
                "status": document.doc_metadata.get("status"),
                "priority": document.doc_metadata.get("priority"),
                "assignee": document.doc_metadata.get("assignee"),
                "reporter": document.doc_metadata.get("reporter"),
                "issue_type": document.doc_metadata.get("issue_type"),
                "labels": document.doc_metadata.get("labels", []),
                "story_points": document.doc_metadata.get("story_points"),
                "sprint": document.doc_metadata.get("sprint"),
                "url": document.source_url,
                "created_at": document.created_at.isoformat(),
                "updated_at": document.updated_at.isoformat()
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise

    async def get_related_tickets(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Search for related Jira tickets based on filters.

        Args:
            context: Dictionary containing:
                - query (str, optional): Search term to filter tickets by title/description
                - status (str, optional): Filter by status (e.g., 'In Progress', 'To Do')
                - assignee (str, optional): Filter by assignee email
                - priority (str, optional): Filter by priority (e.g., 'High', 'Critical')
                - labels (list, optional): Filter by labels
                - limit (int, optional): Maximum number of tickets. Defaults to 50.

        Returns:
            Dictionary with matching tickets list, total count, and filters applied.
        """
        await self.stream_thought("Searching for related Jira tickets...")
        
        query = context.get("query")
        status = context.get("status")
        assignee = context.get("assignee")
        priority = context.get("priority")
        labels = context.get("labels")
        limit = context.get("limit", 50)
        
        step_id = await self.stream_action("get_related_tickets", {
            "query": query,
            "status": status,
            "assignee": assignee,
            "priority": priority,
            "labels": labels,
            "limit": limit
        })
        
        try:
            # Build base query
            db_query = self.db.query(Document).filter(
                Document.brydge_id == self.brydge_id
            )
            
            # Filter by doc_metadata type
            db_query = db_query.filter(
                Document.doc_metadata['type'].astext == 'jira_ticket'
            )
            
            # Apply filters
            if status:
                db_query = db_query.filter(
                    Document.doc_metadata['status'].astext == status
                )
            
            if assignee:
                db_query = db_query.filter(
                    Document.doc_metadata['assignee'].astext == assignee
                )
            
            if priority:
                db_query = db_query.filter(
                    Document.doc_metadata['priority'].astext == priority
                )
            
            if labels:
                db_query = db_query.filter(
                    Document.doc_metadata['labels'].contains(labels)
                )
            
            if query:
                db_query = db_query.filter(
                    (Document.title.ilike(f'%{query}%')) |
                    (Document.content.ilike(f'%{query}%'))
                )
            
            # Execute query with deterministic ordering
            tickets = db_query.order_by(Document.updated_at.desc()).limit(limit).all()
            
            await self.stream_thought(f"Found {len(tickets)} related tickets")
            
            # Build structured result
            result = {
                "tickets": [
                    {
                        "ticket_id": doc.source_id,
                        "title": doc.title,
                        "status": doc.doc_metadata.get("status"),
                        "priority": doc.doc_metadata.get("priority"),
                        "assignee": doc.doc_metadata.get("assignee"),
                        "issue_type": doc.doc_metadata.get("issue_type"),
                        "labels": doc.doc_metadata.get("labels", []),
                        "url": doc.source_url,
                        "updated_at": doc.updated_at.isoformat()
                    }
                    for doc in tickets
                ],
                "total_count": len(tickets),
                "filters": {
                    "query": query,
                    "status": status,
                    "assignee": assignee,
                    "priority": priority,
                    "labels": labels
                }
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise

    async def get_assignee_history(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get all tickets assigned to a specific user.

        Args:
            context: Dictionary containing:
                - assignee (str): Assignee email address
                - status (str, optional): Filter by status
                - limit (int, optional): Maximum number of tickets. Defaults to 100.

        Returns:
            Dictionary with assignee's tickets, grouped by status, with summary statistics.
        """
        await self.stream_thought("Fetching assignee ticket history...")
        
        assignee = context.get("assignee")
        status = context.get("status")
        limit = context.get("limit", 100)
        
        if not assignee:
            raise ValueError("assignee is required")
        
        step_id = await self.stream_action("get_assignee_history", {
            "assignee": assignee,
            "status": status,
            "limit": limit
        })
        
        try:
            # Build query
            db_query = self.db.query(Document).filter(
                Document.brydge_id == self.brydge_id,
                Document.doc_metadata['type'].astext == 'jira_ticket',
                Document.doc_metadata['assignee'].astext == assignee
            )
            
            if status:
                db_query = db_query.filter(
                    Document.doc_metadata['status'].astext == status
                )
            
            # Execute query with deterministic ordering
            tickets = db_query.order_by(Document.updated_at.desc()).limit(limit).all()
            
            await self.stream_thought(f"Found {len(tickets)} tickets for {assignee}")
            
            # Group tickets by status for summary
            grouped_by_status = {}
            for doc in tickets:
                doc_status = doc.doc_metadata.get("status", "Unknown")
                grouped_by_status[doc_status] = grouped_by_status.get(doc_status, 0) + 1
            
            # Calculate total story points
            total_story_points = sum(
                doc.doc_metadata.get("story_points", 0) for doc in tickets
            )
            
            # Build structured result
            result = {
                "assignee": assignee,
                "tickets": [
                    {
                        "ticket_id": doc.source_id,
                        "title": doc.title,
                        "status": doc.doc_metadata.get("status"),
                        "priority": doc.doc_metadata.get("priority"),
                        "story_points": doc.doc_metadata.get("story_points"),
                        "sprint": doc.doc_metadata.get("sprint"),
                        "url": doc.source_url,
                        "updated_at": doc.updated_at.isoformat()
                    }
                    for doc in tickets
                ],
                "total_count": len(tickets),
                "summary": {
                    "by_status": grouped_by_status,
                    "total_story_points": total_story_points
                }
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise
