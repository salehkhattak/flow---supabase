from celery import shared_task
from sqlalchemy.orm import Session
from datetime import datetime
from app.db.database import SessionLocal
from app.models.brydge import Brydge
from app.models.document import Document
from app.models.user import User
from app.brydges.github import GitHubBrydge
from app.brydges.jira import JiraBrydge
from app.brydges.slack import SlackBrydge
from app.services.embeddings import embedding_service
from app.db.vector_store import get_vector_store
import asyncio


@shared_task(name="app.workers.sync_tasks.sync_brydge")
def sync_brydge(brydge_id: int):
    """
    Sync data from a single brydge
    
    This task:
    1. Fetches data from the brydge
    2. Parses it into documents
    3. Generates embeddings
    4. Stores in vector database
    """
    db = SessionLocal()
    brydge = None
    
    try:
        # Get brydge
        brydge = db.query(Brydge).filter(Brydge.id == brydge_id).first()
        
        if not brydge or not brydge.is_active:
            return {"status": "skipped", "reason": "Brydge not found or inactive"}
        
        # Update status
        brydge.sync_status = "syncing"
        brydge.sync_progress = 0
        db.commit()
        
        # Get the appropriate brydge handler
        handler = get_brydge_handler(brydge)
        
        if not handler:
            brydge.sync_status = "failed"
            brydge.sync_error = f"No handler for brydge type: {brydge.brydge_type}"
            db.commit()
            return {"status": "failed", "error": brydge.sync_error}
        
        # Clear existing documents FIRST before any processing (same as disconnect process)
        print(f"Clearing existing documents for brydge {brydge_id}")
        
        try:
            from app.db.vector_store import get_vector_store
            from app.models.document import Document
            
            # Get all documents associated with this brydge
            documents = db.query(Document).filter(Document.brydge_id == brydge_id).all()
            print(f"Found {len(documents)} existing documents to delete")
            
            # Delete from vector store
            for doc in documents:
                if doc.vector_id:
                    try:
                        get_vector_store().delete_document(doc.vector_id)
                    except Exception as vector_error:
                        print(f"Warning: Failed to delete document {doc.vector_id} from vector store: {vector_error}")
            
            # Delete document records from database
            db.query(Document).filter(Document.brydge_id == brydge_id).delete()
            
            print(f"Deleted {len(documents)} documents for brydge {brydge_id}")
            
        except Exception as e:
            print(f"Warning: Failed to delete documents for brydge {brydge_id}: {e}")
            # Rollback and try again
            db.rollback()
        
        db.commit()
        
        # Fetch data
        brydge.sync_progress = 20
        db.commit()
        raw_data = handler.fetch_data()
        
        # Parse into documents
        brydge.sync_progress = 40
        db.commit()
        documents = handler.parse_documents(raw_data)
        
        # Process each document
        brydge.sync_progress = 60
        db.commit()
        processed_count = 0
        for doc_data in documents:
            # Check if document already exists
            existing_doc = db.query(Document).filter(
                Document.brydge_id == brydge_id,
                Document.source_id == doc_data["source_id"]
            ).first()
            
            # Chunk the content if it's too long
            chunks = embedding_service.chunk_text(doc_data["content"], chunk_size=300, chunk_overlap=50)
            
            # Only use the first chunk for MVP (or you could store all chunks separately)
            content_to_embed = chunks[0] if chunks else doc_data["content"]
            
            # Generate embedding
            embedding = asyncio.run(embedding_service.generate_embedding(content_to_embed))
            
            # Store in vector database (use chunked content for embedding, full content for storage)
            vector_id = asyncio.run(get_vector_store().add_document(
                content=doc_data["content"],  # Store full content
                vector=embedding,  # But use chunked embedding
                source=brydge.brydge_type,
                source_id=doc_data["source_id"],
                url=doc_data.get("url", ""),
                title=doc_data.get("title", ""),
                metadata=doc_data.get("metadata", {}),
                brydge_id=brydge_id,
            ))
            
            # Update or create document record
            if existing_doc:
                existing_doc.content = doc_data["content"]
                existing_doc.title = doc_data.get("title")
                existing_doc.source_url = doc_data.get("url")
                existing_doc.vector_id = vector_id
                existing_doc.doc_metadata = doc_data.get("metadata", {})
            else:
                new_doc = Document(
                    brydge_id=brydge_id,
                    source_id=doc_data["source_id"],
                    source_url=doc_data.get("url"),
                    title=doc_data.get("title"),
                    content=doc_data["content"],
                    vector_id=vector_id,
                    doc_metadata=doc_data.get("metadata", {}),
                )
                db.add(new_doc)
            
            processed_count += 1
        
        # Persist all newly added/updated documents before marking completion
        db.commit()
        
        print(f"Celery sync_brydge: persisted {processed_count} documents for brydge {brydge_id}")
        
        # Persist Slack incremental watermarks if applicable
        try:
            if brydge.brydge_type == "slack":
                updated = getattr(handler, "get_updated_watermarks", lambda: {})()
                if updated:
                    cfg = dict(brydge.brydge_config or {})
                    wm = dict(cfg.get("watermarks", {}))
                    wm.update(updated)
                    cfg["watermarks"] = wm
                    brydge.brydge_config = cfg
                    db.commit()
        except Exception as wm_err:
            print(f"Warning: failed to persist Slack watermarks for brydge {brydge_id}: {wm_err}")

        # Update brydge status
        brydge.sync_status = "completed"
        brydge.sync_progress = 100
        brydge.last_sync_at = datetime.now()
        brydge.sync_error = None
        db.commit()
        
        return {
            "status": "success",
            "documents_processed": processed_count,
        }
        
    except Exception as e:
        # Update brydge with error
        if brydge:
            brydge.sync_status = "failed"
            brydge.sync_error = str(e)
            db.commit()
        
        return {"status": "failed", "error": str(e)}
        
    finally:
        db.close()


@shared_task(name="app.workers.sync_tasks.sync_all_brydges")
def sync_all_brydges():
    """Sync all active brydges (scheduled task)"""
    db = SessionLocal()
    
    try:
        # Get all active brydges
        brydges = db.query(Brydge).filter(Brydge.is_active == True).all()
        
        # Trigger sync for each
        for brydge in brydges:
            sync_brydge.delay(brydge.id)
        
        return {
            "status": "success",
            "brydges_queued": len(brydges),
        }
        
    finally:
        db.close()


def get_brydge_handler(brydge: Brydge):
    """Get the appropriate brydge handler"""
    handlers = {
        "github": GitHubBrydge,
        "jira": JiraBrydge,
        "slack": SlackBrydge,
    }
    
    handler_class = handlers.get(brydge.brydge_type)
    if handler_class:
        return handler_class(
            access_token=brydge.access_token,
            config=brydge.brydge_config,
        )
    
    return None