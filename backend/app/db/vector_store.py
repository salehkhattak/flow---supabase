try:
    import weaviate
except ImportError:
    weaviate = None  # type: ignore

from typing import List, Dict, Any
from app.config import settings


class _NoOpVectorStore:
    """Fallback no-op vector store when Weaviate is not installed or configured."""

    def add_document(self, *args, **kwargs) -> str:
        return ""

    def add_documents_batch(self, *args, **kwargs) -> List[str]:
        return []

    def search(self, *args, **kwargs) -> List[Dict[str, Any]]:
        return []

    def hybrid_search(self, *args, **kwargs) -> List[Dict[str, Any]]:
        return []

    def delete_document(self, *args, **kwargs) -> bool:
        return True

    def delete_documents_by_source(self, *args, **kwargs) -> int:
        return 0

    def delete_documents_by_brydge_id(self, *args, **kwargs) -> int:
        return 0

    def clear_all_documents(self, *args, **kwargs) -> Dict[str, int]:
        return {"deleted_count": 0}

    def close(self):
        pass


class VectorStore:
    """Wrapper for Weaviate vector database operations"""
    
    def __init__(self):
        # Configure Weaviate client with API key for cloud services (RBAC enabled)
        print(f"WEAVIATE_URL: {settings.WEAVIATE_URL}")
        print(f"WEAVIATE_API_KEY exists: {hasattr(settings, 'WEAVIATE_API_KEY')}")
        print(f"WEAVIATE_API_KEY value: {getattr(settings, 'WEAVIATE_API_KEY', 'NOT_SET')[:10]}...")
        
        if hasattr(settings, 'WEAVIATE_API_KEY') and settings.WEAVIATE_API_KEY:
            print("Using API key authentication")
            # Use the correct authentication method for RBAC-enabled clusters
            try:
                self.client = weaviate.Client(
                    url=settings.WEAVIATE_URL,
                    auth_client_secret=weaviate.AuthApiKey(api_key=settings.WEAVIATE_API_KEY),
                    additional_headers={
                        "X-API-Key": settings.WEAVIATE_API_KEY
                    }
                )
            except Exception as e:
                print(f"Failed to create Weaviate client with API key: {e}")
                # Try alternative authentication method
                try:
                    self.client = weaviate.Client(
                        url=settings.WEAVIATE_URL,
                        auth_client_secret=weaviate.AuthClientPassword(
                            username="default",
                            password=settings.WEAVIATE_API_KEY
                        )
                    )
                    print("Successfully connected using password authentication")
                except Exception as e2:
                    print(f"Failed to create Weaviate client with password auth: {e2}")
                    raise e2
        else:
            print("No API key found, using no authentication")
            # Fallback to no authentication
            self.client = weaviate.Client(url=settings.WEAVIATE_URL)
        self._ensure_schema()
    
    def _ensure_schema(self):
        """Create schema if it doesn't exist"""
        schema = {
            "class": "Document",
            "description": "Technical documentation and code snippets",
            "vectorizer": "none",  # We'll provide our own vectors
            "properties": [
                {
                    "name": "content",
                    "dataType": ["text"],
                    "description": "The document content",
                },
                {
                    "name": "source",
                    "dataType": ["text"],
                    "description": "Source brydge (github, jira, etc.)",
                },
                {
                    "name": "source_id",
                    "dataType": ["text"],
                    "description": "ID in the source system",
                },
                {
                    "name": "url",
                    "dataType": ["text"],
                    "description": "URL to the original document",
                },
                {
                    "name": "title",
                    "dataType": ["text"],
                    "description": "Document title",
                },
                {
                    "name": "metadata",
                    "dataType": ["text"],
                    "description": "Additional metadata as JSON string",
                },
                {
                    "name": "brydge_id",
                    "dataType": ["int"],
                    "description": "ID of the brydge this document belongs to",
                },
                {
                    "name": "created_at",
                    "dataType": ["date"],
                    "description": "When the document was created",
                },
            ],
        }
        
        # Check if class exists
        try:
            self.client.schema.get("Document")
        except:
            # Create class if it doesn't exist
            self.client.schema.create_class(schema)
    
    async def add_document(
        self,
        content: str,
        vector: List[float],
        source: str,
        source_id: str,
        url: str = "",
        title: str = "",
        metadata: Dict[str, Any] = None,
        brydge_id: int = None,
    ) -> str:
        """Add a document to the vector store"""
        import json
        from datetime import datetime
        
        properties = {
            "content": content,
            "source": source,
            "source_id": source_id,
            "url": url,
            "title": title,
            "metadata": json.dumps(metadata or {}),
            "brydge_id": brydge_id,
            "created_at": datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S.%fZ'),  # RFC3339 format
        }
        
        result = self.client.data_object.create(
            data_object=properties,
            class_name="Document",
            vector=vector,
        )
        
        return result
    
    async def search(
        self,
        query_vector: List[float],
        limit: int = 5,
        brydge_id_filter: int = None,
        offset: int = None,
        after: str = None,
    ) -> List[Dict[str, Any]]:
        """Search for similar documents using semantic similarity"""
        import asyncio
        
        def _search():
            near_vector = {"vector": query_vector}
            
            query = (
                self.client.query
                .get("Document", ["content", "source", "source_id", "url", "title", "metadata"])
                .with_near_vector(near_vector)
                .with_limit(limit)
                .with_additional(["distance", "id"])
            )
            
            # Add pagination parameters
            if offset is not None:
                query = query.with_offset(offset)
            elif after is not None:
                query = query.with_after(after)
            
            # Add brydge_id filter if specified
            if brydge_id_filter:
                query = query.with_where({
                    "path": ["brydge_id"],
                    "operator": "Equal",
                    "valueInt": brydge_id_filter,
                })
            
            result = query.do()
            
            if "data" in result and "Get" in result["data"]:
                return result["data"]["Get"]["Document"]
            return []
        
        # Run the synchronous search in a thread pool
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _search)

    async def hybrid_search(
        self,
        query_text: str,
        query_vector: List[float],
        limit: int = 5,
        brydge_id_filter: int = None,
        offset: int = None,
        after: str = None,
    ) -> List[Dict[str, Any]]:
        """Hybrid search combining semantic similarity and keyword matching"""
        import asyncio
        
        def _hybrid_search():
            results = []
            
            # First, try keyword search for exact matches
            keyword_query = (
                self.client.query
                .get("Document", ["content", "source", "source_id", "url", "title", "metadata"])
                .with_where({
                    "operator": "Or",
                    "operands": [
                        {
                            "path": ["title"],
                            "operator": "ContainsAny",
                            "valueText": [query_text]
                        },
                        {
                            "path": ["content"],
                            "operator": "ContainsAny",
                            "valueText": [query_text]
                        },
                        {
                            "path": ["source_id"],
                            "operator": "ContainsAny",
                            "valueText": [query_text]
                        }
                    ]
                })
                .with_limit(limit // 2)  # Half the results from keyword search
                .with_additional(["id"])
            )
            
            # Add pagination to keyword search
            if offset is not None:
                keyword_query = keyword_query.with_offset(offset)
            elif after is not None:
                keyword_query = keyword_query.with_after(after)
            
            # Add brydge_id filter if specified
            if brydge_id_filter:
                keyword_query = keyword_query.with_where({
                    "path": ["brydge_id"],
                    "operator": "Equal",
                    "valueInt": brydge_id_filter,
                })
            
            keyword_result = keyword_query.do()
            if "data" in keyword_result and "Get" in keyword_result["data"]:
                keyword_docs = keyword_result["data"]["Get"]["Document"]
                results.extend(keyword_docs)
            
            # Then, semantic search for the remaining slots
            remaining_limit = limit - len(results)
            if remaining_limit > 0:
                semantic_query = (
                    self.client.query
                    .get("Document", ["content", "source", "source_id", "url", "title", "metadata"])
                    .with_near_vector({"vector": query_vector})
                    .with_limit(remaining_limit)
                    .with_additional(["distance", "id"])
                )
                
                # Add pagination to semantic search (adjust offset for remaining results)
                if offset is not None:
                    semantic_query = semantic_query.with_offset(offset + len(results))
                elif after is not None:
                    semantic_query = semantic_query.with_after(after)
                
                # Add brydge_id filter if specified
                if brydge_id_filter:
                    semantic_query = semantic_query.with_where({
                        "path": ["brydge_id"],
                        "operator": "Equal",
                        "valueInt": brydge_id_filter,
                    })
                
                semantic_result = semantic_query.do()
                if "data" in semantic_result and "Get" in semantic_result["data"]:
                    semantic_docs = semantic_result["data"]["Get"]["Document"]
                    results.extend(semantic_docs)
            
            # Deduplicate results by ID
            seen_ids = set()
            unique_results = []
            for doc in results:
                doc_id = doc.get('_additional', {}).get('id')
                if doc_id not in seen_ids:
                    seen_ids.add(doc_id)
                    unique_results.append(doc)
            
            return unique_results[:limit]
        
        # Run the synchronous search in a thread pool
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _hybrid_search)
    
    async def delete_by_source(self, source: str, source_id: str):
        """Delete documents from a specific source"""
        where_filter = {
            "operator": "And",
            "operands": [
                {
                    "path": ["source"],
                    "operator": "Equal",
                    "valueText": source,
                },
                {
                    "path": ["source_id"],
                    "operator": "Equal",
                    "valueText": source_id,
                },
            ],
        }
        
        self.client.batch.delete_objects(
            class_name="Document",
            where=where_filter,
        )
    
    def delete_document(self, vector_id: str):
        """Delete a document by its vector ID"""
        try:
            self.client.data_object.delete(
                uuid=vector_id,
                class_name="Document"
            )
            print(f"Successfully deleted document with vector_id: {vector_id}")
        except Exception as e:
            print(f"Failed to delete document with vector_id {vector_id}: {e}")
            raise e
    
    def delete_documents_by_brydge_id(self, brydge_id: int):
        """Delete all documents for a specific brydge_id from Weaviate"""
        try:
            where_filter = {
                "path": ["brydge_id"],
                "operator": "Equal",
                "valueInt": brydge_id,
            }
            
            result = self.client.batch.delete_objects(
                class_name="Document",
                where=where_filter,
            )
            print(f"Successfully deleted documents for brydge_id {brydge_id} from Weaviate")
            return result
        except Exception as e:
            print(f"Failed to delete documents for brydge_id {brydge_id} from Weaviate: {e}")
            raise e
    
    def clear_all_documents(self):
        """Clear all documents from Weaviate (use with caution!)"""
        try:
            deleted_count = 0
            batch_size = 100
            
            while True:
                # Get a batch of documents
                query_result = self.client.query.get("Document", ["_additional"]).with_limit(batch_size).do()
                
                if "data" in query_result and "Get" in query_result["data"] and "Document" in query_result["data"]["Get"]:
                    documents = query_result["data"]["Get"]["Document"]
                    
                    if not documents:  # No more documents
                        break
                    
                    # Delete each document in the batch
                    for doc in documents:
                        doc_id = doc["_additional"]["id"]
                        try:
                            self.client.data_object.delete(uuid=doc_id, class_name="Document")
                            deleted_count += 1
                        except Exception as e:
                            print(f"Warning: Failed to delete document {doc_id}: {e}")
                    
                    print(f"Deleted batch of {len(documents)} documents (total: {deleted_count})")
                else:
                    break
            
            print(f"Successfully cleared {deleted_count} documents from Weaviate")
            return {"deleted_count": deleted_count}
                
        except Exception as e:
            print(f"Failed to clear all documents from Weaviate: {e}")
            raise e

    def close(self):
        """Close the connection"""
        # Weaviate client doesn't need explicit closing
        pass


# Global instance - lazy initialization
vector_store = None

def get_vector_store():
    """Get or create the global vector store instance (graceful fallback if unavailable)."""
    global vector_store
    if vector_store is None:
        if weaviate is None or not settings.WEAVIATE_URL or "localhost" in settings.WEAVIATE_URL:
            vector_store = _NoOpVectorStore()
        else:
            try:
                vector_store = VectorStore()
            except Exception as exc:
                print(f"Weaviate unavailable, using PostgreSQL fallback: {exc}")
                vector_store = _NoOpVectorStore()
    return vector_store