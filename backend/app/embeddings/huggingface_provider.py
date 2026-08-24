import asyncio
from typing import Optional
from app.embeddings.base import EmbeddingProvider
from app.core.logging import get_logger

logger = get_logger(__name__)

class HuggingFaceEmbeddingProvider(EmbeddingProvider):
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self._model_name = model_name
        self._model = None
        self._dimension = None
    
    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                import torch
            except ImportError:
                raise ImportError("Please install sentence-transformers and torch")
            
            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info(f"Loading HuggingFace embedding model {self._model_name} on {device}")
            self._model = SentenceTransformer(self._model_name, device=device)
            self._dimension = self._model.get_sentence_embedding_dimension()

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        
        loop = asyncio.get_event_loop()
        self._load_model()
        
        def _encode():
            embeddings = self._model.encode(
                texts, 
                normalize_embeddings=True, 
                show_progress_bar=False,
                batch_size=32
            )
            return embeddings.tolist()
            
        return await loop.run_in_executor(None, _encode)

    async def embed_query(self, text: str) -> list[float]:
        self._load_model()
        embeddings = await self.embed_documents([text])
        return embeddings[0] if embeddings else []

    @property
    def model_name(self) -> str:
        return self._model_name
    
    @property
    def dimension(self) -> int:
        self._load_model()
        return self._dimension

_provider_instance: Optional[EmbeddingProvider] = None

def get_embedding_provider() -> EmbeddingProvider:
    global _provider_instance
    if _provider_instance is None:
        _provider_instance = HuggingFaceEmbeddingProvider()
    return _provider_instance
