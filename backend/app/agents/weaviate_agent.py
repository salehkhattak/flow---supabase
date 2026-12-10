from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.agents.base import BaseAgent
from app.db.vector_store import get_vector_store
from app.services.embeddings import embedding_service
from app.services.llm import llm_service


class WeaviateQueryAgent(BaseAgent):
    """
    Agent for querying the Weaviate vector database with semantic search and RAG capabilities.
    
    This agent wraps existing VectorStore, EmbeddingService, and LLMService infrastructure
    to provide enhanced search capabilities with confidence scoring, source grouping,
    and natural language question answering.
    """
    
    def __init__(self, execution_id: str, db: Session, user_id: int):
        """Initialize the Weaviate query agent."""
        super().__init__(execution_id, db, user_id)
        self.vector_store = get_vector_store()
        self.embedding_service = embedding_service
        self.llm_service = llm_service
        # Note: No brydge query needed since Weaviate is shared across all users
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the appropriate action based on context."""
        action = context.get("action")
        
        if action == "semantic_search":
            return await self.semantic_search(context)
        elif action == "ask_question":
            return await self.ask_question(context)
        else:
            await self.stream_thought(f"Unknown action: {action}")
            raise ValueError(f"Unknown action: {action}")
    
    async def semantic_search(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform semantic search across all indexed documents with pagination and confidence scoring.

        Args:
            context: Dictionary containing:
                - query (str): Search query text
                - page (int, optional): Page number (1-based). Defaults to 1.
                - page_size (int, optional): Results per page. Defaults to 25. Max 100.
                - total_pages (int, optional): Total pages to fetch for streaming. If provided, performs multi-page search with progress streaming.
                - brydge_id (int, optional): Filter by specific brydge
                - source (str, optional): Filter by source type (github, jira, confluence, slack)
                - use_hybrid (bool, optional): Use hybrid search (keyword + semantic). Defaults to True.

        Returns:
            Dictionary with search results, confidence scores, source grouping, and metadata.
        """
        await self.stream_thought("Performing semantic search across knowledge base...")
        
        # Extract parameters with validation and type coercion (Comment 4)
        query = context.get("query")
        page = max(1, int(context.get("page", 1)))
        page_size = max(1, min(int(context.get("page_size", 25)), 100))  # Cap at 100 to prevent performance issues
        total_pages = context.get("total_pages")  # Optional: for multi-page streaming
        brydge_id = context.get("brydge_id")
        source = context.get("source")
        use_hybrid = context.get("use_hybrid", True)
        
        if not query:
            raise ValueError("Query parameter is required")
        
        # Calculate offset for pagination (Comment 1)
        offset = (page - 1) * page_size
        
        step_id = await self.stream_action("semantic_search", {
            "query": query,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "brydge_id": brydge_id,
            "source": source,
            "use_hybrid": use_hybrid
        })
        
        try:
            await self.stream_thought("Generating query embedding...")
            query_vector = await self.embedding_service.generate_embedding(query)
            
            # Comment 5: Use paginated search with streaming for large result sets
            if total_pages and total_pages > 1:
                await self.stream_thought(f"Performing paginated search across {total_pages} pages...")
                results = await self._paginated_search_with_streaming(
                    query, query_vector, total_pages, page_size, brydge_id, source, use_hybrid
                )
                await self.stream_thought(f"Completed paginated search with {len(results)} total results")
            else:
                await self.stream_thought(f"Searching for page {page} with {page_size} results...")
                
                # Use hybrid search by default for better results
                if use_hybrid:
                    results = await self.vector_store.hybrid_search(query, query_vector, page_size, brydge_id, offset=offset)
                else:
                    results = await self.vector_store.search(query_vector, page_size, brydge_id, offset=offset)
                
                await self.stream_thought(f"Found {len(results)} results")
            
            # Comment 2: Automatic refinement and fallback logic
            min_results_threshold = 5
            min_confidence_threshold = 0.3
            
            # Check if we need refinement
            needs_refinement = len(results) < min_results_threshold
            
            if needs_refinement and use_hybrid:
                await self.stream_thought("Low result count, trying semantic search as fallback...")
                # Try semantic search with higher limit
                fallback_results = await self.vector_store.search(query_vector, page_size * 2, brydge_id, offset=offset)
                if len(fallback_results) > len(results):
                    results = fallback_results
                    use_hybrid = False
                    await self.stream_thought(f"Fallback search found {len(results)} results")
            elif needs_refinement and not use_hybrid:
                await self.stream_thought("Low result count, trying hybrid search as fallback...")
                # Try hybrid search with higher limit
                fallback_results = await self.vector_store.hybrid_search(query, query_vector, page_size * 2, brydge_id, offset=offset)
                if len(fallback_results) > len(results):
                    results = fallback_results
                    use_hybrid = True
                    await self.stream_thought(f"Fallback search found {len(results)} results")
            
            # Process results to add confidence scores (Comment 3: Handle missing distance)
            processed_results = []
            valid_confidences = []  # Only include results with valid confidence scores
            
            for result in results:
                distance = result.get('_additional', {}).get('distance')
                
                # Comment 3: Treat missing distance as None, don't compute confidence
                if distance is not None:
                    confidence = self._calculate_confidence(distance)
                    valid_confidences.append(confidence)
                else:
                    confidence = None
                
                processed_result = {
                    "content": result.get("content"),
                    "title": result.get("title"),
                    "source": result.get("source"),
                    "source_id": result.get("source_id"),
                    "url": result.get("url"),
                    "confidence": confidence,
                    "distance": distance,
                    "brydge_id": result.get("brydge_id")
                }
                processed_results.append(processed_result)
            
            # Filter by source if specified
            if source:
                processed_results = [r for r in processed_results if r.get('source') == source]
            
            # Group results by source
            grouped_by_source = self._group_by_source(processed_results)
            
            # Calculate statistics (Comment 3: Only use valid confidences)
            avg_confidence = sum(valid_confidences) / len(valid_confidences) if valid_confidences else 0
            max_confidence = max(valid_confidences) if valid_confidences else 0
            
            # Check if average confidence is too low and try refinement
            if avg_confidence < min_confidence_threshold and len(valid_confidences) > 0:
                await self.stream_thought(f"Low average confidence ({avg_confidence:.2f}), trying alternative search mode...")
                if use_hybrid:
                    # Try semantic search
                    refined_results = await self.vector_store.search(query_vector, page_size, brydge_id, offset=offset)
                else:
                    # Try hybrid search
                    refined_results = await self.vector_store.hybrid_search(query, query_vector, page_size, brydge_id, offset=offset)
                
                # Process refined results
                refined_processed = []
                refined_confidences = []
                for result in refined_results:
                    distance = result.get('_additional', {}).get('distance')
                    if distance is not None:
                        confidence = self._calculate_confidence(distance)
                        refined_confidences.append(confidence)
                    else:
                        confidence = None
                    
                    refined_processed.append({
                        "content": result.get("content"),
                        "title": result.get("title"),
                        "source": result.get("source"),
                        "source_id": result.get("source_id"),
                        "url": result.get("url"),
                        "confidence": confidence,
                        "distance": distance,
                        "brydge_id": result.get("brydge_id")
                    })
                
                # Use refined results if they have better confidence
                refined_avg = sum(refined_confidences) / len(refined_confidences) if refined_confidences else 0
                if refined_avg > avg_confidence:
                    processed_results = refined_processed
                    valid_confidences = refined_confidences
                    avg_confidence = refined_avg
                    max_confidence = max(refined_confidences) if refined_confidences else 0
                    use_hybrid = not use_hybrid  # Toggle search type
                    await self.stream_thought(f"Refined search improved confidence to {avg_confidence:.2f}")
            
            # Calculate statistics per source (Comment 3: Handle None confidences gracefully)
            source_stats = {}
            for source_name, docs in grouped_by_source.items():
                source_confidences = [doc['confidence'] for doc in docs if doc['confidence'] is not None]
                source_stats[source_name] = {
                    "count": len(docs),
                    "avg_confidence": sum(source_confidences) / len(source_confidences) if source_confidences else 0
                }
            
            # Comment 1: Include pagination info in result
            pagination_info = {
                "page": page,
                "page_size": page_size,
                "offset": offset
            }
            if total_pages:
                pagination_info["total_pages"] = total_pages
            
            result = {
                "query": query,
                "results": processed_results,
                "total_count": len(processed_results),
                "grouped_by_source": source_stats,
                "statistics": {
                    "avg_confidence": avg_confidence,
                    "highest_confidence": max_confidence,
                    "search_type": "hybrid" if use_hybrid else "semantic"
                },
                "filters": {"brydge_id": brydge_id, "source": source},
                "pagination": pagination_info
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise
    
    async def ask_question(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Answer a question using RAG (Retrieval Augmented Generation) pattern.

        Args:
            context: Dictionary containing:
                - question (str): Question to answer
                - limit (int, optional): Number of documents to retrieve. Defaults to 5.
                - brydge_id (int, optional): Filter by specific brydge
                - source (str, optional): Filter by source type

        Returns:
            Dictionary with generated answer, source documents, and confidence scores.
        """
        await self.stream_thought("Answering question using knowledge base...")
        
        # Extract parameters with validation and type coercion (Comment 4)
        question = context.get("question")
        limit = max(1, int(context.get("limit", 5)))
        brydge_id = context.get("brydge_id")
        source = context.get("source")
        
        if not question:
            raise ValueError("Question parameter is required")
        
        step_id = await self.stream_action("ask_question", {
            "question": question,
            "limit": limit,
            "brydge_id": brydge_id,
            "source": source
        })
        
        try:
            await self.stream_thought("Retrieving relevant documents...")
            query_vector = await self.embedding_service.generate_embedding(question)
            
            # Search for relevant documents using hybrid search
            results = await self.vector_store.hybrid_search(question, query_vector, limit, brydge_id)
            
            # Comment 2: Automatic refinement for ask_question
            min_results_threshold = 3
            min_confidence_threshold = 0.3
            
            # Check if we need refinement
            if len(results) < min_results_threshold:
                await self.stream_thought("Low result count, trying semantic search as fallback...")
                # Try semantic search with higher limit
                fallback_results = await self.vector_store.search(query_vector, limit * 2, brydge_id)
                if len(fallback_results) > len(results):
                    results = fallback_results
                    await self.stream_thought(f"Fallback search found {len(results)} results")
            
            # Filter by source if specified
            if source:
                results = [r for r in results if r.get('source') == source]
            
            # Add confidence scores to results (Comment 3: Handle missing distance)
            valid_confidences = []
            for result in results:
                distance = result.get('_additional', {}).get('distance')
                if distance is not None:
                    confidence = self._calculate_confidence(distance)
                    valid_confidences.append(confidence)
                else:
                    confidence = None
                result['confidence'] = confidence
            
            await self.stream_thought(f"Found {len(results)} relevant documents")
            
            # Check if average confidence is too low and try refinement
            avg_confidence = sum(valid_confidences) / len(valid_confidences) if valid_confidences else 0
            if avg_confidence < min_confidence_threshold and len(valid_confidences) > 0:
                await self.stream_thought(f"Low average confidence ({avg_confidence:.2f}), trying semantic search...")
                # Try semantic search
                refined_results = await self.vector_store.search(query_vector, limit, brydge_id)
                
                # Process refined results
                refined_confidences = []
                for result in refined_results:
                    distance = result.get('_additional', {}).get('distance')
                    if distance is not None:
                        confidence = self._calculate_confidence(distance)
                        refined_confidences.append(confidence)
                    else:
                        confidence = None
                    result['confidence'] = confidence
                
                # Use refined results if they have better confidence
                refined_avg = sum(refined_confidences) / len(refined_confidences) if refined_confidences else 0
                if refined_avg > avg_confidence:
                    results = refined_results
                    valid_confidences = refined_confidences
                    avg_confidence = refined_avg
                    await self.stream_thought(f"Refined search improved confidence to {avg_confidence:.2f}")
            
            await self.stream_thought("Generating answer with LLM...")
            
            # Generate answer using RAG pattern
            answer = await self.llm_service.generate_answer(question, results)
            
            await self.stream_thought("Answer generated successfully")
            
            # Format source documents for response
            source_documents = []
            for doc in results:
                content = doc.get("content", "")
                excerpt = content[:200] + "..." if len(content) > 200 else content
                
                source_documents.append({
                    "title": doc.get("title"),
                    "source": doc.get("source"),
                    "url": doc.get("url"),
                    "confidence": doc.get("confidence"),
                    "excerpt": excerpt
                })
            
            result = {
                "question": question,
                "answer": answer,
                "source_documents": source_documents,
                "total_sources": len(results),
                "avg_confidence": avg_confidence,
                "filters": {"brydge_id": brydge_id, "source": source}
            }
            
            await self.complete_action(step_id, result)
            return result
            
        except Exception as e:
            await self.fail_action(step_id, str(e))
            raise
    
    def _calculate_confidence(self, distance: float) -> float:
        """
        Convert Weaviate distance to confidence score.
        
        Args:
            distance: Distance from Weaviate (lower is better)
            
        Returns:
            Confidence score between 0 and 1 (higher is better)
        """
        return 1 / (1 + distance)
    
    def _group_by_source(self, results: List[Dict]) -> Dict[str, List[Dict]]:
        """
        Group results by source type.
        
        Args:
            results: List of result dictionaries
            
        Returns:
            Dictionary with source as key and list of results as value
        """
        grouped = {}
        for result in results:
            source = result.get('source', 'unknown')
            if source not in grouped:
                grouped[source] = []
            grouped[source].append(result)
        return grouped
    
    async def _paginated_search_with_streaming(
        self, 
        query: str, 
        query_vector: List[float], 
        total_pages: int, 
        page_size: int, 
        brydge_id: int = None, 
        source: str = None, 
        use_hybrid: bool = True
    ) -> List[Dict]:
        """
        Perform paginated search with streaming progress updates (Comment 5).
        
        Args:
            query: Search query text
            query_vector: Query embedding vector
            total_pages: Number of pages to fetch
            page_size: Results per page
            brydge_id: Filter by brydge ID
            source: Filter by source
            use_hybrid: Use hybrid search
            
        Returns:
            Combined results from all pages
        """
        all_results = []
        
        for page in range(1, total_pages + 1):
            offset = (page - 1) * page_size
            
            # Stream progress per page (Comment 5)
            await self.stream_thought(f"Fetched page {page}/{total_pages}")
            
            # Perform search for this page
            if use_hybrid:
                page_results = await self.vector_store.hybrid_search(
                    query, query_vector, page_size, brydge_id, offset=offset
                )
            else:
                page_results = await self.vector_store.search(
                    query_vector, page_size, brydge_id, offset=offset
                )
            
            all_results.extend(page_results)
            
            # Stream interim batch count (Comment 5)
            await self.stream_thought(f"Fetched {len(all_results)}/{total_pages * page_size} total results")
            
            # Optional: emit intermediate stream_action updates per page
            if page < total_pages:  # Don't emit for the last page
                await self.stream_action("paginated_search_progress", {
                    "current_page": page,
                    "total_pages": total_pages,
                    "results_so_far": len(all_results)
                })
        
        return all_results
