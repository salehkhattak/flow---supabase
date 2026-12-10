from typing import List
from openai import AsyncOpenAI
from app.config import settings
import tiktoken


class EmbeddingService:
    """Service for generating embeddings using OpenAI or NVIDIA"""
    
    def __init__(self):
        if settings.LLM_PROVIDER == "nvidia":
            self.client = AsyncOpenAI(
                api_key=settings.NVIDIA_API_KEY,
                base_url=settings.NVIDIA_BASE_URL,
            )
            self.model = settings.NVIDIA_EMBEDDING_MODEL
        else:  # openai
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            self.model = settings.OPENAI_EMBEDDING_MODEL
        
        self.encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        embeddings = await self.generate_embeddings([text])
        return embeddings[0]
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        # Remove empty strings
        texts = [t for t in texts if t.strip()]
        
        if not texts:
            return []
        
        try:
            # NVIDIA embeddings
            if settings.LLM_PROVIDER == "nvidia":
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=texts,
                    extra_body={"input_type": "query"}
                )
            else:
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=texts,
                )
            return [item.embedding for item in response.data]
        except Exception as e:
            print(f"Error generating embeddings: {e}")
            raise
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text"""
        return len(self.encoding.encode(text))
    
    def chunk_text(
        self,
        text: str,
        chunk_size: int = None,
        chunk_overlap: int = None,
    ) -> List[str]:
        """
        Split text into chunks with overlap
        
        Args:
            text: Text to chunk
            chunk_size: Maximum tokens per chunk
            chunk_overlap: Number of overlapping tokens between chunks
        """
        chunk_size = chunk_size or settings.CHUNK_SIZE
        chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
        
        # Encode text to tokens
        tokens = self.encoding.encode(text)
        
        chunks = []
        start = 0
        
        while start < len(tokens):
            end = start + chunk_size
            chunk_tokens = tokens[start:end]
            chunk_text = self.encoding.decode(chunk_tokens)
            chunks.append(chunk_text)
            
            # Move start position with overlap
            start = end - chunk_overlap
            
            # Break if we're at the end
            if end >= len(tokens):
                break
        
        return chunks


# Global instance
embedding_service = EmbeddingService()