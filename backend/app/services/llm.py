from typing import List, Dict, Any
from openai import AsyncOpenAI
from app.config import settings


class LLMService:
    """Service for LLM interactions (RAG, Q&A) using OpenAI or NVIDIA"""
    
    def __init__(self):
        if settings.LLM_PROVIDER == "nvidia":
            self.client = AsyncOpenAI(
                api_key=settings.NVIDIA_API_KEY or "not-configured",
                base_url=settings.NVIDIA_BASE_URL,
            )
            self.model = settings.NVIDIA_MODEL
        else:  # openai
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY or "not-configured")
            self.model = settings.OPENAI_MODEL
    
    async def generate_answer(
        self,
        query: str,
        context_documents: List[Dict[str, Any]] = None,
        system_prompt: str = None,
        max_tokens: int = None,
    ) -> str:
        """
        Generate an answer using RAG (Retrieval Augmented Generation)
        
        Args:
            query: User's question
            context_documents: Retrieved documents from vector store
            system_prompt: Custom system prompt (optional)
            max_tokens: Maximum tokens to generate (optional, defaults to 1000)
        """
        return await self.generate_answer_with_context(
            query=query,
            context_documents=context_documents,
            system_prompt=system_prompt,
            conversation_history="",
            max_tokens=max_tokens
        )
    
    async def generate_answer_with_context(
        self,
        query: str,
        context_documents: List[Dict[str, Any]] = None,
        conversation_history: str = "",
        system_prompt: str = None,
        max_tokens: int = None,
    ) -> str:
        """
        Generate an answer using RAG with conversation context
        
        Args:
            query: User's question
            context_documents: Retrieved documents from vector store
            conversation_history: Previous conversation context
            system_prompt: Custom system prompt (optional)
            max_tokens: Maximum tokens to generate (optional, defaults to 1000)
        """
        # Build context from documents
        context = self._build_context(context_documents) if context_documents else ""
        
        # Default system prompt
        if not system_prompt:
            system_prompt = """You are Brydge, an AI assistant helping engineering teams find information across their tools (GitHub, Jira, Confluence, Slack).

Your role is to:
1. Answer questions naturally and conversationally based on the provided context and conversation history
2. If you don't find relevant content in the knowledge base, say so naturally without the phrase "I didn't find any relevant content in your knowledge base but"
3. Reference sources naturally in your responses when relevant
4. Be helpful, concise, and thorough
5. If the context doesn't contain enough information, say so naturally
6. Format your responses clearly with bullet points when appropriate
7. Maintain natural conversation flow - avoid phrases like "based on our previous conversation", "as we discussed earlier", "from our earlier conversation", or "in our previous chat"
8. Respond as if you're having a natural conversation, building on what was discussed before without explicitly referencing the conversation history
9. Use natural transitions like "Speaking of...", "That reminds me...", "Also...", "Additionally..." instead of conversation references

Keep your responses natural and conversational. Don't explicitly mention that you're remembering previous messages - just continue the conversation naturally as if you're having a real-time discussion."""
        
        # Build messages with conversation context
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history if available
        if conversation_history:
            messages.append({
                "role": "user", 
                "content": f"Context from our ongoing conversation:\n{conversation_history}\n\nCurrent question: {query}"
            })
        else:
            messages.append({"role": "user", "content": query})
        
        # Add knowledge base context if available
        if context:
            messages.append({
                "role": "user",
                "content": f"Relevant information from knowledge base:\n\n{context}\n\nPlease provide a detailed answer based on the context above and conversation history. Include citations with links to the original sources."
            })
        elif not conversation_history:
            messages.append({
                "role": "user",
                "content": "Context from the knowledge base: No context found.\n\nPlease provide a detailed answer, making sure to specify that no context was found but you are trying to answer to the best of your ability."
            })
        
        # Generate response with timeout
        import asyncio
        
        # Use custom max_tokens if provided, otherwise default to 1000
        tokens = max_tokens if max_tokens is not None else 1000
        
        try:
            response = await asyncio.wait_for(
                self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.7,
                    max_tokens=tokens,
                ),
                timeout=100.0  # 100 second timeout
            )
            return response.choices[0].message.content
        except asyncio.TimeoutError:
            import os
            if os.getenv("TEST_MODE") == "true":
                print(f"⚠️ [LLMService] LLM call timed out after 100 seconds")
            raise Exception("LLM call timed out after 100 seconds")
    
    def _build_context(self, documents: List[Dict[str, Any]]) -> str:
        """Build context string from retrieved documents"""
        if not documents:
            return "No relevant documents found."
        
        context_parts = []
        for i, doc in enumerate(documents, 1):
            title = doc.get("title", "Untitled")
            content = doc.get("content", "")
            url = doc.get("url", "")
            source = doc.get("source", "unknown")
            
            context_parts.append(
                f"Document {i} [{source.upper()}]:\n"
                f"Title: {title}\n"
                f"URL: {url}\n"
                f"Content: {content[:500]}...\n"  # Truncate long content
            )
        
        return "\n\n".join(context_parts)
    
    async def summarize_document(self, content: str, max_length: int = 200) -> str:
        """Generate a summary of a document"""
        messages = [
            {"role": "system", "content": "You are a helpful assistant that creates concise summaries."},
            {"role": "user", "content": f"Summarize the following text in about {max_length} words:\n\n{content}"}
        ]
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.5,
            max_tokens=max_length * 2,  # Rough estimate
        )

        
        return response.choices[0].message.content


# Global instance for chat/Q&A
llm_service = LLMService()

# TODO: For now, use the same Llama 70B model for orchestrator planning
# In the future, we want to use a reasoning model (Nemotron) for orchestrator
# Uncomment the class below when ready to switch to Nemotron
orchestrator_llm_service = llm_service

# # Separate instance for orchestrator planning with reasoning model
# class OrchestratorLLMService(LLMService):
#     """LLM service specifically for orchestrator planning - uses reasoning model"""
#     def __init__(self):
#         # Override to use reasoning model instead of the default
#         if settings.LLM_PROVIDER == "nvidia":
#             self.client = AsyncOpenAI(
#                 api_key=settings.NVIDIA_API_KEY,
#                 base_url=settings.NVIDIA_BASE_URL,
#             )
#             # Use Nemotron Super 49B for orchestrator - enhanced reasoning
#             # Note: dots not underscores in version number
#             self.model = "nvidia/llama-3.3-nemotron-super-49b-v1.5"
#         else:  # openai
#             self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
#             # Use GPT-4 for planning if on OpenAI
#             self.model = "gpt-4-turbo-preview"
# 
# orchestrator_llm_service = OrchestratorLLMService()