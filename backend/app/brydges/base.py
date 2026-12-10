from abc import ABC, abstractmethod
from typing import List, Dict, Any
from app.utils.oauth_utils import content_enhancer


class BaseBrydge(ABC):
    """Base class for all brydges"""
    
    def __init__(self, access_token: str, config: Dict[str, Any] = None):
        self.access_token = access_token
        self.config = config or {}
    
    @abstractmethod
    def fetch_data(self) -> List[Dict[str, Any]]:
        """
        Fetch raw data from the brydge
        
        Returns:
            List of raw data items from the brydge
        """
        pass
    
    @abstractmethod
    def parse_documents(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Parse raw data into standardized document format
        
        Args:
            raw_data: Raw data from fetch_data()
        
        Returns:
            List of documents in standard format:
            {
                "source_id": "unique-id-in-source-system",
                "title": "Document Title",
                "content": "Full text content",
                "url": "https://link-to-original",
                "metadata": {"key": "value", ...}
            }
        """
        pass
    
    def _make_request(self, method: str, url: str, **kwargs) -> Dict[str, Any]:
        """Helper method for making HTTP requests with proper error handling"""
        import httpx
        
        headers = kwargs.get("headers", {})
        headers["Authorization"] = f"Bearer {self.access_token}"
        kwargs["headers"] = headers
        
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.request(method, url, **kwargs)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            print(f"HTTP error {e.response.status_code} for {method} {url}: {e.response.text}")
            raise Exception(f"HTTP {e.response.status_code}: {e.response.text}")
        except httpx.ConnectError as e:
            print(f"Connection error for {method} {url}: {e}")
            raise Exception(f"Connection error: {e}")
        except httpx.TimeoutException as e:
            print(f"Timeout error for {method} {url}: {e}")
            raise Exception(f"Request timeout: {e}")
        except Exception as e:
            print(f"Unexpected error for {method} {url}: {e}")
            raise Exception(f"Request failed: {e}")
    
    def create_enhanced_content(
        self,
        content: str,
        title: str = "",
        url: str = "",
        metadata: Dict[str, Any] = None
    ) -> str:
        """
        Create enhanced content for better searchability
        
        Args:
            content: Original content
            title: Document title
            url: Document URL
            metadata: Additional metadata
        
        Returns:
            Enhanced content string
        """
        return content_enhancer.create_enhanced_content(content, title, url, metadata)
    
    def standardize_document(
        self,
        source_id: str,
        title: str,
        content: str,
        url: str = "",
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Standardize document format for consistent processing
        
        Args:
            source_id: Unique identifier in source system
            title: Document title
            content: Document content
            url: Document URL
            metadata: Additional metadata
        
        Returns:
            Standardized document dictionary
        """
        if metadata is None:
            metadata = {}
        
        return {
            "source_id": source_id,
            "title": title,
            "content": content,
            "url": url,
            "metadata": metadata
        }