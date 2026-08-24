import asyncio
from typing import Optional
from app.reranking.base import Reranker
from app.retrieval.models import RetrievalResult
from app.core.logging import get_logger

logger = get_logger(__name__)

class CrossEncoderReranker(Reranker):
    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self._model_name = model_name
        self._model = None
        
    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import CrossEncoder
                import torch
            except ImportError:
                raise ImportError("Please install sentence-transformers and torch")
            
            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info(f"Loading CrossEncoder reranker model {self._model_name} on {device}")
            self._model = CrossEncoder(self._model_name, device=device)

    async def rerank(
        self,
        query: str,
        candidates: list[RetrievalResult],
        top_k: int = 8,
    ) -> list[RetrievalResult]:
        if not candidates:
            return []
            
        loop = asyncio.get_event_loop()
        self._load_model()
        
        pairs = [[query, chunk.source_code] for chunk in candidates]
        
        def _predict():
            return self._model.predict(pairs)
            
        scores = await loop.run_in_executor(None, _predict)
        
        for chunk, score in zip(candidates, scores):
            chunk.score = float(score)
            
        return sorted(candidates, key=lambda x: x.score, reverse=True)[:top_k]

_reranker_instance: Optional[Reranker] = None

def get_reranker() -> Reranker:
    global _reranker_instance
    if _reranker_instance is None:
        _reranker_instance = CrossEncoderReranker()
    return _reranker_instance
