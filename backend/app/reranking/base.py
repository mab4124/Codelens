from abc import ABC, abstractmethod
from app.retrieval.models import RetrievalResult

class Reranker(ABC):
    @abstractmethod
    async def rerank(
        self,
        query: str,
        candidates: list[RetrievalResult],
        top_k: int = 8,
    ) -> list[RetrievalResult]:
        pass
