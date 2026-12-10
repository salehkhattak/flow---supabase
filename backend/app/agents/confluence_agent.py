from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.agents.base import BaseAgent
from app.models.brydge import Brydge
from app.models.document import Document
from datetime import datetime


class ConfluenceAgent(BaseAgent):
    def __init__(self, execution_id: str, db: Session, user_id: int):
        super().__init__(execution_id, db, user_id)
        
        # Query for user's Confluence brydge
        self.brydge = db.query(Brydge).filter(
            Brydge.user_id == user_id,
            Brydge.brydge_type == "confluence",
            Brydge.is_active == True
        ).first()
        
        if not self.brydge:
            raise ValueError("No active Confluence brydge found for user. Please connect your Confluence account first.")
        
        self.brydge_id = self.brydge.id

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        action = context.get("action")
        
        if action == "search_docs":
            return await self.search_docs(context)
        elif action == "get_page_content":
            return await self.get_page_content(context)
        else:
            await self.stream_thought(f"Unknown action: {action}")
            raise ValueError(f"Unknown action: {action}")

    async def search_docs(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Search for Confluence pages based on query and filters.

        Args:
            context: Dictionary containing:
                - query (str): Search term to filter pages by title/content
                - space (str, optional): Filter by space key (e.g., 'ENG')
                - author (str, optional): Filter by author email
                - labels (list, optional): Filter by labels
                - limit (int, optional): Maximum number of pages. Defaults to 20.

        Returns:
            Dictionary with matching pages list, total count, and search metadata.
        """
        await self.stream_thought("Searching Confluence documentation...")
        
        query = context.get("query")
        space = context.get("space")
        author = context.get("author")
        labels = context.get("labels")
        limit = context.get("limit", 20)
        
        if not query:
            raise ValueError("query is required")
        
        step_id = await self.stream_action("search_docs", {
            "query": query,
            "space": space,
            "author": author,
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
                Document.doc_metadata['type'].astext == 'confluence_page'
            )
            
            # Filter by query
            db_query = db_query.filter(
                (Document.title.ilike(f'%{query}%')) |
                (Document.content.ilike(f'%{query}%'))
            )
            
            # Apply additional filters
            if space:
                db_query = db_query.filter(
                    Document.doc_metadata['space'].astext == space
                )
            
            if author:
                db_query = db_query.filter(
                    Document.doc_metadata['author'].astext == author
                )
            
            if labels:
                db_query = db_query.filter(
                    Document.doc_metadata['labels'].contains(labels)
                )
            
            # Execute query with deterministic ordering
            pages = db_query.order_by(Document.updated_at.desc()).limit(limit).all()
            
            await self.stream_thought(f"Found {len(pages)} pages matching '{query}'")
            
            # Build structured result
            result = {
                "query": query,
                "pages": [
                    {
                        "page_id": doc.source_id,
                        "title": doc.title,
                        "space": doc.doc_metadata.get("space"),
                        "space_name": doc.doc_metadata.get("space_name"),
                        "author": doc.doc_metadata.get("author"),
                        "version": doc.doc_metadata.get("version"),
                        "labels": doc.doc_metadata.get("labels", []),
                        "url": doc.source_url,
                        "excerpt": doc.content[:200] + "..." if len(doc.content) > 200 else doc.content,
                        "updated_at": doc.updated_at.isoformat()
                    }
                    for doc in pages
                ],
                "total_count": len(pages),
                "filters": {
                    "space": space,
                    "author": author,
                    "labels": labels
                }
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise

    async def get_page_content(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get the full content of a specific Confluence page.

        Args:
            context: Dictionary containing:
                - page_id (str): Confluence page ID (e.g., 'CONF-1001')

        Returns:
            Dictionary with full page content, metadata, and version history.
        """
        await self.stream_thought("Fetching Confluence page content...")
        
        page_id = context.get("page_id")
        if not page_id:
            raise ValueError("page_id is required")
        
        step_id = await self.stream_action("get_page_content", {"page_id": page_id})
        
        try:
            # Query document by brydge_id and source_id
            document = self.db.query(Document).filter(
                Document.brydge_id == self.brydge_id,
                Document.source_id == page_id
            ).first()
            
            if not document:
                raise ValueError(f"Page {page_id} not found")
            
            # Verify it's a Confluence page
            if document.doc_metadata.get("type") != "confluence_page":
                raise ValueError(f"Document {page_id} is not a Confluence page")
            
            await self.stream_thought(f"Retrieved page: {document.title}")
            
            # Build structured result
            result = {
                "page_id": page_id,
                "title": document.title,
                "content": document.content,
                "space": document.doc_metadata.get("space"),
                "space_name": document.doc_metadata.get("space_name"),
                "author": document.doc_metadata.get("author"),
                "last_modified_by": document.doc_metadata.get("last_modified_by"),
                "version": document.doc_metadata.get("version"),
                "labels": document.doc_metadata.get("labels", []),
                "url": document.source_url,
                "created_at": document.created_at.isoformat(),
                "updated_at": document.updated_at.isoformat(),
                "content_length": len(document.content)
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise
