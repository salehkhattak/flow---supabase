from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime, timedelta
import hashlib
from app.services.embeddings import embedding_service
from app.services.llm import llm_service
from app.db.vector_store import get_vector_store
from app.db.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.models.brydge import Brydge
from app.models.document import Document

router = APIRouter()

# Simple in-memory cache for dashboard data
dashboard_cache = {}

def clear_dashboard_cache():
    """Clear the dashboard cache - useful when brydges are synced"""
    global dashboard_cache
    dashboard_cache.clear()
    print("Dashboard cache cleared")

def clear_user_cache(user_id: int):
    """Clear cache for a specific user"""
    global dashboard_cache
    keys_to_remove = [key for key in dashboard_cache.keys() if str(user_id) in key]
    for key in keys_to_remove:
        del dashboard_cache[key]
    print(f"Cleared cache for user {user_id}, removed {len(keys_to_remove)} entries")

def get_cache_key(user_id: int, brydges: List[Brydge], cache_type: str) -> str:
    """Generate a cache key based on user ID and brydge sync times"""
    # Create a string with user ID and last sync times of all brydges
    sync_times = [str(b.last_sync_at) if b.last_sync_at else "never" for b in brydges]
    cache_string = f"{user_id}_{cache_type}_{'_'.join(sync_times)}"
    return hashlib.md5(cache_string.encode()).hexdigest()


def rank_and_mix_results(all_results: List[dict], query: str, limit: int) -> List[dict]:
    """
    Rank and mix results from different sources based on relevance to the query.
    
    This function:
    1. Calculates relevance scores based on query-source matching
    2. Sorts results by relevance score
    3. Ensures diversity by limiting results per source
    4. Returns the top results mixed by relevance
    """
    if not all_results:
        return []
    
    # Define source relevance keywords
    source_keywords = {
        'github': ['git', 'commit', 'repository', 'repo', 'pull request', 'pr', 'issue', 'code', 'branch', 'merge'],
        'slack': ['message', 'chat', 'conversation', 'team', 'channel', 'discussion'],
        'jira': ['ticket', 'issue', 'bug', 'task', 'project', 'sprint', 'epic'],
        'confluence': ['document', 'wiki', 'page', 'knowledge', 'article', 'guide']
    }
    
    # Calculate relevance scores
    query_lower = query.lower()
    scored_results = []
    
    for result in all_results:
        source = result.get('source', '').lower()
        title = result.get('title', '').lower()
        content = result.get('content', '').lower()
        
        # Base score from vector similarity (if available)
        base_score = 0.5
        if '_additional' in result and 'distance' in result['_additional']:
            # Convert distance to similarity score (lower distance = higher similarity)
            distance = result['_additional']['distance']
            base_score = max(0, 1 - distance)
        
        # Boost score based on source relevance to query
        source_boost = 0
        if source in source_keywords:
            for keyword in source_keywords[source]:
                if keyword in query_lower:
                    source_boost += 0.3
        
        # Boost score based on title/content relevance
        content_boost = 0
        query_words = query_lower.split()
        for word in query_words:
            if word in title:
                content_boost += 0.2
            if word in content:
                content_boost += 0.1
        
        # Calculate final score
        final_score = base_score + source_boost + content_boost
        
        scored_results.append((final_score, result))
    
    # Sort by relevance score (highest first)
    scored_results.sort(key=lambda x: x[0], reverse=True)
    
    # Ensure diversity by limiting results per source
    source_counts = {}
    final_results = []
    
    for score, result in scored_results:
        source = result.get('source', 'unknown')
        source_count = source_counts.get(source, 0)
        
        # Allow more results from highly relevant sources
        max_per_source = 15 if source in ['github', 'jira'] else 10
        
        if source_count < max_per_source:
            final_results.append(result)
            source_counts[source] = source_count + 1
        
        # Stop if we have enough results
        if len(final_results) >= limit * 2:
            break
    
    # Debug: Log ranking results
    print(f"Search debug - Ranking: {len(all_results)} total, {len(final_results)} after ranking")
    ranked_source_counts = {}
    for result in final_results[:10]:  # Show top 10
        source = result.get('source', 'unknown')
        ranked_source_counts[source] = ranked_source_counts.get(source, 0) + 1
    print(f"Search debug - Top 10 by source: {ranked_source_counts}")
    
    return final_results[:limit]


class SearchRequest(BaseModel):
    """Search request model"""
    query: str
    limit: int = 5
    source_filter: Optional[str] = None


class SearchResponse(BaseModel):
    """Search response model"""
    answer: str
    sources: List[dict]
    query: str


class SearchResultsRequest(BaseModel):
    """Search results request model (without LLM answer)"""
    query: str
    limit: int = 20
    source_filter: Optional[List[str]] = None


class SearchResultsResponse(BaseModel):
    """Search results response model (without LLM answer)"""
    results: List[dict]
    query: str
    total_count: int


class AIOverviewRequest(BaseModel):
    """AI Overview request model"""
    query: str
    results: List[dict]


class AIOverviewResponse(BaseModel):
    """AI Overview response model"""
    overview: str


class DigestItem(BaseModel):
    """Digest item model"""
    title: str
    description: str
    source: str
    timestamp: str


class DigestResponse(BaseModel):
    """Digest response model"""
    items: List[DigestItem]


class ActionItem(BaseModel):
    """Action item model"""
    title: str
    description: str
    priority: str
    source: str
    timestamp: str
    url: Optional[str] = None


class ActionResponse(BaseModel):
    """Action response model"""
    items: List[ActionItem]


@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Search the knowledge base and generate an answer
    
    This endpoint:
    1. Generates an embedding for the query
    2. Searches the vector database for similar documents
    3. Uses LLM to generate a contextualized answer
    """
    try:
        # Get active brydges for the current user
        active_brydges = db.query(Brydge).filter(Brydge.user_id == current_user.id, Brydge.is_active == True).all()
        active_brydge_ids = [b.id for b in active_brydges]
        
        # Generate query embedding
        query_embedding = await embedding_service.generate_embedding(request.query)
        
        # Search vector database using hybrid search, filtering by active brydges
        results = []
        for brydge_id in active_brydge_ids:
            brydge_results = await get_vector_store().hybrid_search(
                query_text=request.query,
                query_vector=query_embedding,
                limit=request.limit,
                brydge_id_filter=brydge_id,
            )
            results.extend(brydge_results)
        
        # Deduplicate results if necessary (e.g., if multiple brydges return same document)
        if results:
            # Use a safer way to deduplicate results
            unique_results = {}
            for doc in results:
                # Try to get a unique identifier for the document
                doc_id = None
                if '_additional' in doc and 'id' in doc['_additional']:
                    doc_id = doc['_additional']['id']
                elif 'id' in doc:
                    doc_id = doc['id']
                elif 'url' in doc:
                    doc_id = doc['url']
                else:
                    # Fallback to using the entire document as key
                    doc_id = str(doc)
                
                if doc_id not in unique_results:
                    unique_results[doc_id] = doc
            
            results = list(unique_results.values())
        
        # Generate answer using LLM
        if results:
            answer = await llm_service.generate_answer(
                query=request.query,
                context_documents=results,
            )
        else:
            answer = await llm_service.generate_answer(
                query=request.query
            )
        return SearchResponse(
            answer=answer,
            sources=results,
            query=request.query,
        )
        
    except Exception as e:
        import traceback
        error_details = {
            "error": str(e),
            "type": type(e).__name__,
            "traceback": traceback.format_exc()
        }
        print(f"Search error: {error_details}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search-results", response_model=SearchResultsResponse)
async def search_results(request: SearchResultsRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Search the knowledge base and return results without LLM answer
    
    This endpoint:
    1. Generates an embedding for the query
    2. Searches the vector database for similar documents
    3. Returns the raw results without LLM processing
    """
    try:
        # Get active brydges for the current user
        active_brydges = db.query(Brydge).filter(Brydge.user_id == current_user.id, Brydge.is_active == True).all()
        active_brydge_ids = [b.id for b in active_brydges]
        
        # Debug: Log brydge information
        print(f"Search debug - User {current_user.id} has {len(active_brydges)} active brydges:")
        for brydge in active_brydges:
            # Count documents for this brydge
            doc_count = db.query(Document).filter(Document.brydge_id == brydge.id).count()
            print(f"  - Brydge {brydge.id}: {brydge.brydge_type} (last sync: {brydge.last_sync_at}, docs: {doc_count})")
        
        # Apply source filter if provided
        if request.source_filter:
            filtered_brydges = [b for b in active_brydges if b.brydge_type in request.source_filter]
            active_brydge_ids = [b.id for b in filtered_brydges]
            print(f"Search debug - After source filter: {len(filtered_brydges)} brydges, IDs: {active_brydge_ids}")
        
        if not active_brydge_ids:
            return SearchResultsResponse(
                results=[],
                query=request.query,
                total_count=0
            )
        
        # Generate query embedding
        query_embedding = await embedding_service.generate_embedding(request.query)
        
        # Search vector database using hybrid search, filtering by active brydges
        all_results = []
        for brydge_id in active_brydge_ids:
            try:
                brydge_results = await get_vector_store().hybrid_search(
                    query_text=request.query,
                    query_vector=query_embedding,
                    limit=request.limit * 2,  # Get more results for better ranking
                    brydge_id_filter=brydge_id,
                )
                print(f"Search debug - Brydge {brydge_id} returned {len(brydge_results) if brydge_results else 0} results")
                if brydge_results:
                    # Debug: Show first few results from this brydge
                    for i, result in enumerate(brydge_results[:3]):
                        source = result.get('source', 'unknown')
                        title = result.get('title', 'No title')[:30]
                        print(f"  {i+1}. {source}: {title}")
                    all_results.extend(brydge_results)
            except Exception as e:
                print(f"Search failed for brydge {brydge_id}: {e}")
                continue
        
        # Apply relevance-based ranking and mixing
        results = rank_and_mix_results(all_results, request.query, request.limit)
        
        # Debug: Log final results
        print(f"Search debug - Final results: {len(results)} documents")
        for i, result in enumerate(results[:5]):  # Show first 5 results
            source = result.get('source', 'unknown')
            title = result.get('title', 'No title')[:50]
            print(f"  {i+1}. {source}: {title}")
        
        return SearchResultsResponse(
            results=results,
            query=request.query,
            total_count=len(results)
        )
        
    except Exception as e:
        import traceback
        error_details = {
            "error": str(e),
            "type": type(e).__name__,
            "traceback": traceback.format_exc()
        }
        print(f"Search results error: {error_details}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai-overview", response_model=AIOverviewResponse)
async def generate_ai_overview(request: AIOverviewRequest, current_user: User = Depends(get_current_user)):
    """
    Generate AI overview of search results
    
    This endpoint:
    1. Takes search results and query
    2. Uses LLM to generate a 3-sentence overview
    3. Returns the overview
    """
    try:
        if not request.results:
            return AIOverviewResponse(overview="No results found for your search query.")
        
        # Prepare document data for LLM
        doc_data = []
        for doc in request.results[:10]:  # Limit to top 10 results for overview
            doc_data.append({
                "title": doc.get("title", "Untitled"),
                "content": doc.get("content", "")[:300],  # Truncate for LLM
                "source": doc.get("source", "unknown"),
                "url": doc.get("url", "")
            })
        
        # Generate overview using LLM
        overview_prompt = f"""Based on the following search results for the query "{request.query}", generate a concise 3-sentence overview that summarizes the key findings.

Search Results:
{str(doc_data)}

Please provide exactly 3 sentences that:
1. Summarize what was found
2. Highlight the most relevant information
3. Mention the key sources

Be concise and informative. Do not include URLs or specific document names."""

        overview = await llm_service.generate_answer(
            query=overview_prompt,
            system_prompt="You are a helpful assistant that creates concise summaries of search results. Always provide exactly 3 sentences that are informative and well-structured."
        )
        
        return AIOverviewResponse(overview=overview)
        
    except Exception as e:
        import traceback
        error_details = {
            "error": str(e),
            "type": type(e).__name__,
            "traceback": traceback.format_exc()
        }
        print(f"AI Overview error: {error_details}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get statistics about the knowledge base for the current user"""
    try:
        # Get active brydges for the current user
        active_brydges = db.query(Brydge).filter(Brydge.user_id == current_user.id, Brydge.is_active == True).all()
        active_brydge_ids = [b.id for b in active_brydges]
        
        # Count documents in database for each brydge
        from app.models.document import Document
        total_docs = 0
        brydge_counts = {}
        
        for brydge in active_brydges:
            doc_count = db.query(Document).filter(Document.brydge_id == brydge.id).count()
            brydge_counts[brydge.brydge_type] = doc_count
            total_docs += doc_count
        
        return {
            "total_documents": total_docs,
            "brydge_counts": brydge_counts,
            "active_brydges": len(active_brydges)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard/digest", response_model=DigestResponse)
async def get_dashboard_digest(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Get digest of recent activity across all user's brydges
    
    This endpoint:
    1. Fetches recent documents from all active brydges
    2. Uses LLM to generate a summary of recent activity
    3. Returns formatted digest items
    """
    try:
        # Get active brydges for the current user
        active_brydges = db.query(Brydge).filter(Brydge.user_id == current_user.id, Brydge.is_active == True).all()
        active_brydge_ids = [b.id for b in active_brydges]
        
        print(f"User {current_user.id} has {len(active_brydges)} active brydges: {[b.brydge_type for b in active_brydges]}")
        
        # Debug: Check each brydge's sync status and document count
        for brydge in active_brydges:
            doc_count = db.query(Document).filter(Document.brydge_id == brydge.id).count()
            print(f"  - {brydge.brydge_type}: {doc_count} documents, last sync: {brydge.last_sync_at}")
        
        if not active_brydge_ids:
            print("No active brydges found")
            return DigestResponse(items=[])
        
        # Check cache first
        cache_key = get_cache_key(current_user.id, active_brydges, "digest")
        if cache_key in dashboard_cache:
            print(f"Digest: Returning cached data for user {current_user.id}")
            return dashboard_cache[cache_key]
        
        # Get recent documents from the last 14 days based on actual activity time
        recent_date = datetime.utcnow() - timedelta(days=14)
        recent_docs = []
        
        # Debug: Check Slack documents specifically
        for brydge in active_brydges:
            if brydge.brydge_type == 'slack':
                slack_docs = db.query(Document).filter(Document.brydge_id == brydge.id).all()
                print(f"    Slack debug: {len(slack_docs)} total docs")
                if slack_docs:
                    # Check date range of Slack docs
                    oldest = min(doc.created_at for doc in slack_docs)
                    newest = max(doc.created_at for doc in slack_docs)
                    print(f"    Slack doc date range: {oldest} to {newest}")
                    
                    # Check recent Slack docs (last 7 days)
                    recent_slack = [doc for doc in slack_docs if doc.created_at >= recent_date]
                    print(f"    Recent Slack docs (7 days): {len(recent_slack)}")
                    
                    # Check Slack docs with timestamp metadata
                    with_timestamp = [doc for doc in slack_docs if doc.doc_metadata.get('timestamp')]
                    print(f"    Slack docs with timestamp metadata: {len(with_timestamp)}")
                    
                    if with_timestamp:
                        # Check actual message timestamps
                        recent_by_timestamp = 0
                        for doc in with_timestamp:
                            try:
                                ts = float(doc.doc_metadata.get('timestamp', '0'))
                                msg_time = datetime.fromtimestamp(ts)
                                if msg_time >= recent_date:
                                    recent_by_timestamp += 1
                            except:
                                pass
                        print(f"    Recent by message timestamp: {recent_by_timestamp}")
        
        # Process documents in batches to avoid memory issues
        batch_size = 100
        offset = 0
        total_processed = 0
        slack_recent = 0
        github_recent = 0
        
        while True:
            # Get a batch of documents
            batch_docs = db.query(Document).filter(
                Document.brydge_id.in_(active_brydge_ids)
            ).offset(offset).limit(batch_size).all()
            
            if not batch_docs:
                break
                
            print(f"Digest: Processing batch {offset//batch_size + 1}, {len(batch_docs)} documents")
            
            for doc in batch_docs:
                brydge = next((b for b in active_brydges if b.id == doc.brydge_id), None)
                if not brydge:
                    continue
                    
                # Check if document is recent based on actual activity time
                is_recent = False
                if brydge.brydge_type == 'slack':
                    # For Slack, use document creation time since it's incremental sync
                    # (only new messages since last sync are synced)
                    is_recent = doc.created_at >= recent_date
                    if is_recent:
                        slack_recent += 1
                elif brydge.brydge_type == 'github':
                    # For GitHub, use the commit date from metadata
                    commit_date_str = doc.doc_metadata.get('date', '')
                    if commit_date_str:
                        try:
                            # GitHub dates are in ISO format
                            commit_time = datetime.fromisoformat(commit_date_str.replace('Z', '+00:00'))
                            is_recent = commit_time >= recent_date
                        except (ValueError, TypeError):
                            # Fallback to document creation time
                            is_recent = doc.created_at >= recent_date
                    else:
                        is_recent = doc.created_at >= recent_date
                    
                    if is_recent:
                        github_recent += 1
                else:
                    # For other sources, use document creation time
                    is_recent = doc.created_at >= recent_date
                    
                if is_recent:
                    recent_docs.append(doc)
                    
                total_processed += 1
            
            offset += batch_size
            
            # Break if we have enough recent docs
            if len(recent_docs) >= 20:
                break
        
        print(f"Digest: Processed {total_processed} total docs, found {slack_recent} recent Slack, {github_recent} recent GitHub")
        
        # Sort by actual activity time and limit
        def get_activity_timestamp(doc):
            brydge = next((b for b in active_brydges if b.id == doc.brydge_id), None)
            if brydge and brydge.brydge_type == 'slack':
                # For Slack, use document creation time since it's incremental sync
                return doc.created_at.timestamp()
            elif brydge and brydge.brydge_type == 'github':
                # For GitHub, use date from metadata
                date_str = doc.doc_metadata.get('date', '')
                if date_str:
                    try:
                        commit_time = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                        return commit_time.timestamp()
                    except (ValueError, TypeError):
                        pass
            # Fallback to document creation time
            return doc.created_at.timestamp()
        
        recent_docs.sort(key=get_activity_timestamp, reverse=True)
        recent_docs = recent_docs[:20]
        
        print(f"Found {len(recent_docs)} recent documents in the last 7 days")
        
        # Debug: Show document breakdown by source
        doc_by_source = {}
        for doc in recent_docs:
            brydge = next((b for b in active_brydges if b.id == doc.brydge_id), None)
            source = brydge.brydge_type if brydge else "unknown"
            doc_by_source[source] = doc_by_source.get(source, 0) + 1
        print(f"Documents by source: {doc_by_source}")
        
        if not recent_docs:
            # Try to get any documents from the last 30 days if no recent ones
            older_date = datetime.utcnow() - timedelta(days=30)
            recent_docs = db.query(Document).filter(
                Document.brydge_id.in_(active_brydge_ids),
                Document.created_at >= older_date
            ).order_by(desc(Document.created_at)).limit(20).all()
            print(f"Found {len(recent_docs)} documents in the last 30 days")
            
            if not recent_docs:
                print("No documents found in the last 30 days")
                return DigestResponse(items=[])
        
        # Prepare document data for LLM with recency information
        doc_data = []
        for i, doc in enumerate(recent_docs):
            brydge = next((b for b in active_brydges if b.id == doc.brydge_id), None)
            
            # Calculate recency score (higher = more recent)
            recency_score = len(recent_docs) - i
            
            doc_data.append({
                "title": doc.title or "Untitled",
                "content": doc.content[:500],  # Truncate for LLM
                "source": brydge.brydge_type if brydge else "unknown",
                "created_at": doc.created_at.isoformat(),
                "url": doc.source_url
            })
        
        # Debug: Log the data being sent to LLM
        print(f"Digest: Sending {len(doc_data)} documents to LLM")
        sources_in_data = set(doc.get('source', 'unknown') for doc in doc_data)
        print(f"Digest: Sources in data: {sources_in_data}")
        
        # Use LLM to generate digest summary
        digest_prompt = f"""Based on the following recent activity from the user's connected tools, create a brief digest of the most important items that happened "while they were away".

        Recent activity data:
        {str(doc_data)}

        Please respond with 2-4 bullet points, each on a new line, starting with a bullet point character (-).
        - Prioritize the most recent items based on created_at timestamps
        - Include activity from different sources when available
        - Focus on recent and noteworthy updates
        - Be concise but informative
        - Write in plain text only
        - Don't be overly restrictive - include items that show recent activity
        - Clearly indicate the source (GitHub, Slack, etc.) for each item
        - Don't include timestamps or excessive technical details"""

        digest_summary = await llm_service.generate_answer(
            query=digest_prompt,
            system_prompt="You are a helpful assistant that creates engaging summaries of recent activity. Be concise and focus on the most important updates. IMPORTANT: If you see data from multiple sources in the provided data, include items from each source. Don't say there's no data from other sources - work with what's provided."
        )
        
        # Parse the LLM response into structured items
        items = []
        lines = digest_summary.strip().split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('-') or line.startswith('•'):
                # Extract the content after the bullet
                content = line[1:].strip()
                # Remove markdown formatting
                content = content.replace('**', '').replace('*', '').replace('__', '').replace('_', '')
                if content:
                    # Try to extract source and timestamp from the content
                    timestamp = "Recently"
                    
                    # Determine source from digest item content (LLM should include source in text)
                    source = "Unknown"
                    
                    # Look for source keywords in the digest item text
                    content_lower = content.lower()
                    if 'github' in content_lower or 'commit' in content_lower or 'pull request' in content_lower or 'repository' in content_lower:
                        source = 'GitHub'
                    elif 'slack' in content_lower or 'message' in content_lower or 'channel' in content_lower:
                        source = 'Slack'
                    elif 'jira' in content_lower or 'ticket' in content_lower or 'issue' in content_lower:
                        source = 'Jira'
                    elif 'confluence' in content_lower or 'wiki' in content_lower or 'document' in content_lower:
                        source = 'Confluence'
                    
                    # Simple timestamp detection
                    if any(word in content.lower() for word in ['today', 'yesterday', 'hours ago', 'minutes ago']):
                        timestamp = "Recently"
                    elif any(word in content.lower() for word in ['week', 'days ago']):
                        timestamp = "This week"
                    
                    items.append(DigestItem(
                        title=content[:60] + "..." if len(content) > 60 else content,
                        description=content,
                        source=source,
                        timestamp=timestamp
                    ))
        
        # Limit to 4 items max
        result = DigestResponse(items=items[:4])
        
        # Cache the result
        dashboard_cache[cache_key] = result
        print(f"Digest: Cached data for user {current_user.id}")
        
        return result
        
    except Exception as e:
        import traceback
        print(f"Digest error: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard/actions", response_model=ActionResponse)
async def get_dashboard_actions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Get urgent action items across all user's brydges
    
    This endpoint:
    1. Fetches documents that might require action
    2. Uses LLM to identify urgent items
    3. Returns formatted action items with priorities
    """
    try:
        # Get active brydges for the current user
        active_brydges = db.query(Brydge).filter(Brydge.user_id == current_user.id, Brydge.is_active == True).all()
        active_brydge_ids = [b.id for b in active_brydges]
        
        print(f"Actions: User {current_user.id} has {len(active_brydges)} active brydges: {[b.brydge_type for b in active_brydges]}")
        
        # Debug: Check each brydge's sync status and document count
        for brydge in active_brydges:
            doc_count = db.query(Document).filter(Document.brydge_id == brydge.id).count()
            print(f"  - {brydge.brydge_type}: {doc_count} documents, last sync: {brydge.last_sync_at}")
        
        if not active_brydge_ids:
            print("Actions: No active brydges found")
            return ActionResponse(items=[])
        
        # Check cache first
        cache_key = get_cache_key(current_user.id, active_brydges, "actions")
        if cache_key in dashboard_cache:
            print(f"Actions: Returning cached data for user {current_user.id}")
            return dashboard_cache[cache_key]
        
        # Get recent documents that might need action (last 14 days) based on actual activity time
        recent_date = datetime.utcnow() - timedelta(days=14)
        recent_docs = []
        
        # Debug: Check Slack documents specifically
        for brydge in active_brydges:
            if brydge.brydge_type == 'slack':
                slack_docs = db.query(Document).filter(Document.brydge_id == brydge.id).all()
                print(f"    Slack debug: {len(slack_docs)} total docs")
                if slack_docs:
                    # Check date range of Slack docs
                    oldest = min(doc.created_at for doc in slack_docs)
                    newest = max(doc.created_at for doc in slack_docs)
                    print(f"    Slack doc date range: {oldest} to {newest}")
                    
                    # Check recent Slack docs (last 14 days)
                    recent_slack = [doc for doc in slack_docs if doc.created_at >= recent_date]
                    print(f"    Recent Slack docs (14 days): {len(recent_slack)}")
                    
                    # Check Slack docs with timestamp metadata
                    with_timestamp = [doc for doc in slack_docs if doc.doc_metadata.get('timestamp')]
                    print(f"    Slack docs with timestamp metadata: {len(with_timestamp)}")
                    
                    if with_timestamp:
                        # Check actual message timestamps
                        recent_by_timestamp = 0
                        for doc in with_timestamp:
                            try:
                                ts = float(doc.doc_metadata.get('timestamp', '0'))
                                msg_time = datetime.fromtimestamp(ts)
                                if msg_time >= recent_date:
                                    recent_by_timestamp += 1
                            except:
                                pass
                        print(f"    Recent by message timestamp: {recent_by_timestamp}")
        
        # Process documents in batches to avoid memory issues
        batch_size = 100
        offset = 0
        total_processed = 0
        slack_recent = 0
        github_recent = 0
        
        while True:
            # Get a batch of documents
            batch_docs = db.query(Document).filter(
                Document.brydge_id.in_(active_brydge_ids)
            ).offset(offset).limit(batch_size).all()
            
            if not batch_docs:
                break
                
            print(f"Actions: Processing batch {offset//batch_size + 1}, {len(batch_docs)} documents")
            
            for doc in batch_docs:
                brydge = next((b for b in active_brydges if b.id == doc.brydge_id), None)
                if not brydge:
                    continue
                    
                # Check if document is recent based on actual activity time
                is_recent = False
                if brydge.brydge_type == 'slack':
                    # For Slack, use document creation time since it's incremental sync
                    # (only new messages since last sync are synced)
                    is_recent = doc.created_at >= recent_date
                    if is_recent:
                        slack_recent += 1
                elif brydge.brydge_type == 'github':
                    # For GitHub, use the commit date from metadata
                    commit_date_str = doc.doc_metadata.get('date', '')
                    if commit_date_str:
                        try:
                            # GitHub dates are in ISO format
                            commit_time = datetime.fromisoformat(commit_date_str.replace('Z', '+00:00'))
                            is_recent = commit_time >= recent_date
                        except (ValueError, TypeError):
                            # Fallback to document creation time
                            is_recent = doc.created_at >= recent_date
                    else:
                        is_recent = doc.created_at >= recent_date
                    
                    if is_recent:
                        github_recent += 1
                else:
                    # For other sources, use document creation time
                    is_recent = doc.created_at >= recent_date
                    
                if is_recent:
                    recent_docs.append(doc)
                    
                total_processed += 1
            
            offset += batch_size
            
            # Break if we have enough recent docs
            if len(recent_docs) >= 30:
                break
        
        print(f"Actions: Processed {total_processed} total docs, found {slack_recent} recent Slack, {github_recent} recent GitHub")
        print(f"Actions: recent_date threshold: {recent_date}")
        print(f"Actions: Found {len(recent_docs)} documents after filtering")
        
        # Debug: Show sample Slack document timestamps
        slack_docs = [doc for doc in recent_docs if next((b for b in active_brydges if b.id == doc.brydge_id), None) and next((b for b in active_brydges if b.id == doc.brydge_id), None).brydge_type == 'slack']
        if slack_docs:
            sample_slack = slack_docs[0]
            print(f"Sample Slack doc: {sample_slack.title} - metadata: {sample_slack.doc_metadata}")
        else:
            print("No Slack documents found in recent_docs")
        
        # Sort by actual activity time and limit
        def get_activity_timestamp(doc):
            brydge = next((b for b in active_brydges if b.id == doc.brydge_id), None)
            if brydge and brydge.brydge_type == 'slack':
                # For Slack, use document creation time since it's incremental sync
                return doc.created_at.timestamp()
            elif brydge and brydge.brydge_type == 'github':
                # For GitHub, use date from metadata
                date_str = doc.doc_metadata.get('date', '')
                if date_str:
                    try:
                        commit_time = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                        return commit_time.timestamp()
                    except (ValueError, TypeError):
                        pass
            # Fallback to document creation time
            return doc.created_at.timestamp()
        
        recent_docs.sort(key=get_activity_timestamp, reverse=True)
        recent_docs = recent_docs[:30]
        
        print(f"Actions: Found {len(recent_docs)} recent documents in the last 30 days")
        
        # Debug: Show document breakdown by source
        doc_by_source = {}
        for doc in recent_docs:
            brydge = next((b for b in active_brydges if b.id == doc.brydge_id), None)
            source = brydge.brydge_type if brydge else "unknown"
            doc_by_source[source] = doc_by_source.get(source, 0) + 1
            
            # Debug: Show GitHub document details
            if brydge and brydge.brydge_type == 'github':
                print(f"GitHub doc: {doc.title} - created: {doc.created_at} - metadata: {doc.doc_metadata}")
        print(f"Actions - Documents by source: {doc_by_source}")
        
        if not recent_docs:
            # Try to get any documents from the last 90 days if no recent ones
            older_date = datetime.utcnow() - timedelta(days=90)
            recent_docs = db.query(Document).filter(
                Document.brydge_id.in_(active_brydge_ids),
                Document.created_at >= older_date
            ).order_by(desc(Document.created_at)).limit(30).all()
            print(f"Actions: Found {len(recent_docs)} documents in the last 90 days")
            
            if not recent_docs:
                print("Actions: No documents found in the last 30 days")
                return ActionResponse(items=[])
        
        # Get user's Slack user ID for prioritization
        slack_user_id = None
        slack_brydge = next((b for b in active_brydges if b.brydge_type == 'slack'), None)
        if slack_brydge and slack_brydge.brydge_config:
            slack_user_id = slack_brydge.brydge_config.get('slack_id')
        
        # Prepare document data for LLM with recency information and username mentions
        doc_data = []
        for i, doc in enumerate(recent_docs):
            brydge = next((b for b in active_brydges if b.id == doc.brydge_id), None)
            
            # Calculate recency score (higher = more recent)
            recency_score = len(recent_docs) - i
            
            # Check if this is a Slack message that mentions the user
            mentions_user = False
            if brydge and brydge.brydge_type == 'slack' and slack_user_id:
                if doc.content:
                    # Check for Slack user ID mention format (<@USER_ID>)
                    if f"<@{slack_user_id}>" in doc.content:
                        mentions_user = True
                    # Check metadata for mention indicators
                    elif doc.doc_metadata and doc.doc_metadata.get('has_mentions', False):
                        mentions_user = True
            
            doc_data.append({
                "title": doc.title or "Untitled",
                "content": (doc.content or "")[:500],  # Truncate for LLM, handle None content
                "source": brydge.brydge_type if brydge else "unknown",
                "created_at": doc.created_at.isoformat(),
                "url": doc.source_url,
                "mentions_user": mentions_user,
                "recency_score": recency_score
            })
        
        # Use LLM to identify action items
        username_instruction = ""
        if slack_user_id:
            username_instruction = f"\n\nIMPORTANT: Any Slack messages that mention '<@{slack_user_id}>' are DIRECTLY ADDRESSED TO THE USER and should be the HIGHEST PRIORITY. These messages should ALWAYS appear at the top of the action list as they represent tasks or communications specifically assigned to the user. When creating action items for these messages, frame them as 'Fix [issue] because you were mentioned on Slack'."
        
        action_prompt = f"""Based on the following recent activity from the user's connected tools, identify items that might require attention or follow-up.

        Recent activity data:
        {str(doc_data)}

        Please respond with 2-5 action items, each on a new line, starting with a bullet point character (-).
        - Prioritize the most recent items based on created_at timestamps
        - Include items from different sources when available
        - Focus on recent activity that might need follow-up
        - Be specific about what action is needed
        - Write in plain text only
        - Be concise - don't include timestamps or excessive context
        - Don't be overly restrictive - include items that could benefit from attention
        - For each action item, clearly indicate the source (GitHub, Slack, etc.) in the text{username_instruction}"""

        # Enhanced system prompt with username prioritization
        system_prompt = "You are a helpful assistant that identifies urgent action items from recent activity. Focus on items that require immediate or near-term attention. CRITICAL: Always try to include action items from multiple different sources (GitHub, Slack, Jira, Confluence) when available - do not focus on just one source."
        
        if slack_user_id:
            system_prompt += f" IMPORTANT: Messages that mention '<@{slack_user_id}>' are directly addressed to the user and must be prioritized above all other items. These represent tasks specifically assigned to the user and should always appear first in the action list. When creating action items for these messages, frame them as 'Fix [issue] because you were mentioned on Slack'."
        
        action_summary = await llm_service.generate_answer(
            query=action_prompt,
            system_prompt=system_prompt
        )
        
        # Parse the LLM response into structured items
        items = []
        lines = action_summary.strip().split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('-') or line.startswith('•'):
                # Extract the content after the bullet
                content = line[1:].strip()
                # Remove markdown formatting
                content = content.replace('**', '').replace('*', '').replace('__', '').replace('_', '')
                if content:
                    # Remove any priority indicators from the content
                    clean_content = content
                    if content.upper().startswith('[HIGH]'):
                        clean_content = content[6:].strip()
                    elif content.upper().startswith('[MEDIUM]'):
                        clean_content = content[8:].strip()
                    
                    # Determine priority based on content analysis
                    priority = "MEDIUM"
                    high_priority_keywords = ['urgent', 'critical', 'security', 'bug', 'fix', 'blocked', 'broken', 'error', 'failing', 'deadline', 'asap']
                    
                    # Look for source keywords in the action item text
                    content_lower = clean_content.lower()
                    
                    # Check if this action item is from a Slack message that mentions the user
                    is_username_mention = False
                    if slack_user_id and 'slack' in content_lower:
                        # Check for Slack user ID mentions
                        if f"<@{slack_user_id}>" in clean_content:
                            is_username_mention = True
                            priority = "HIGH"  # User ID mentions are always high priority
                    
                    if any(word in clean_content.lower() for word in high_priority_keywords):
                        priority = "HIGH"
                    
                    # Determine source from action item content (LLM should include source in text)
                    source = "Unknown"
                    action_url = None
                    if 'github' in content_lower or 'commit' in content_lower or 'pull request' in content_lower or 'repository' in content_lower:
                        source = 'GitHub'
                    elif 'slack' in content_lower or 'message' in content_lower or 'channel' in content_lower:
                        source = 'Slack'
                    elif 'jira' in content_lower or 'ticket' in content_lower or 'issue' in content_lower:
                        source = 'Jira'
                    elif 'confluence' in content_lower or 'wiki' in content_lower or 'document' in content_lower:
                        source = 'Confluence'
                    
                    # Try to find a matching document for URL
                    for doc_info in doc_data:
                        doc_source = doc_info.get('source', '').lower()
                        if (source.lower() == doc_source and 
                            (any(word in clean_content.lower() for word in doc_info.get('title', '').lower().split()[:5]) or
                             any(word in clean_content.lower() for word in doc_info.get('content', '').lower().split()[:10]))):
                            action_url = doc_info.get('url')
                            break
                    
                    # Simple timestamp
                    timestamp = "Recently"
                    if any(word in clean_content.lower() for word in ['today', 'yesterday', 'hours ago']):
                        timestamp = "Today"
                    elif any(word in clean_content.lower() for word in ['week', 'days ago']):
                        timestamp = "This week"
                    
                    
                    items.append(ActionItem(
                        title=clean_content[:60] + "..." if len(clean_content) > 60 else clean_content,
                        description=clean_content,
                        priority=priority,
                        source=source,
                        timestamp=timestamp,
                        url=action_url
                    ))
        
        # Sort by priority with username mentions at the top
        def sort_key(item):
            # Username mentions get highest priority (0)
            if slack_user_id and item.source == 'Slack':
                # Check for Slack user ID mentions in the description
                if f"<@{slack_user_id}>" in item.description:
                    return (0, item.priority != "HIGH", item.priority)
            # Then by priority (HIGH first, then MEDIUM)
            return (1, item.priority != "HIGH", item.priority)
        
        items.sort(key=sort_key)
        
        # Limit to 5 items max
        result = ActionResponse(items=items[:5])
        
        # Cache the result
        dashboard_cache[cache_key] = result
        print(f"Actions: Cached data for user {current_user.id}")
        
        return result
        
    except Exception as e:
        import traceback
        print(f"Actions error: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/dashboard/clear-cache")
async def clear_dashboard_cache_endpoint(current_user: User = Depends(get_current_user)):
    """Clear the dashboard cache for the current user"""
    clear_user_cache(current_user.id)
    return {"message": "Dashboard cache cleared"}