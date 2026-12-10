from typing import List
from openai import AsyncOpenAI
from app.config import settings

try:
    import tiktoken
    _ENCODING = tiktoken.encoding_for_model("gpt-3.5-turbo")
except Exception:
    _ENCODING = None


class EmbeddingService:
    """Service for generating embeddings using OpenAI or NVIDIA"""

    def __init__(self):
        if settings.LLM_PROVIDER == "nvidia":
            self.client = AsyncOpenAI(
                api_key=settings.NVIDIA_API_KEY or "not-configured",
                base_url=settings.NVIDIA_BASE_URL,
            )
            self.model = settings.NVIDIA_EMBEDDING_MODEL
        else:
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY or "not-configured")
            self.model = settings.OPENAI_EMBEDDING_MODEL

        self.encoding = _ENCODING

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        embeddings = await self.generate_embeddings([text])
        return embeddings[0]

    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        texts = [t for t in texts if t.strip()]
        if not texts:
            return []

        try:
            if settings.LLM_PROVIDER == "nvidia":
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=texts,
                    extra_body={"input_type": "query"},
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
        if self.encoding is not None:
            return len(self.encoding.encode(text))
        return max(1, len(text) // 4)

    def chunk_text(
        self,
        text: str,
        chunk_size: int = None,
        chunk_overlap: int = None,
    ) -> List[str]:
        """Split text into chunks with overlap"""
        chunk_size = chunk_size or settings.CHUNK_SIZE
        chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

        if self.encoding is not None:
            tokens = self.encoding.encode(text)
            chunks = []
            start = 0
            while start < len(tokens):
                end = start + chunk_size
                chunks.append(self.encoding.decode(tokens[start:end]))
                start = end - chunk_overlap
                if end >= len(tokens):
                    break
            return chunks

        # Character-based fallback (~4 chars per token)
        char_size = chunk_size * 4
        char_overlap = chunk_overlap * 4
        chunks = []
        start = 0
        while start < len(text):
            end = start + char_size
            chunks.append(text[start:end])
            start = max(start + 1, end - char_overlap)
            if end >= len(text):
                break
        return chunks


embedding_service = EmbeddingService()
