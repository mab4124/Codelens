import asyncio
from app.database.session import AsyncSession
from app.embeddings.base import EmbeddingProvider
from app.retrieval.models import SearchRequest, RetrievalResult
from app.retrieval.vector_retriever import VectorRetriever
from app.retrieval.lexical_retriever import LexicalRetriever
from app.retrieval.fusion import reciprocal_rank_fusion

class HybridRetriever:
    def __init__(
        self,
        db: AsyncSession,
        embedding_provider: EmbeddingProvider,
        vector_weight: float = 0.6,
        lexical_weight: float = 0.4,
    ):
        self.vector_retriever = VectorRetriever(db, embedding_provider)
        self.lexical_retriever = LexicalRetriever(db)
        self.vector_weight = vector_weight
        self.lexical_weight = lexical_weight

    async def search(self, request: SearchRequest) -> list[RetrievalResult]:
        vector_results, lexical_results = await asyncio.gather(
            self.vector_retriever.search(request),
            self.lexical_retriever.search(request),
        )
        
        fused = reciprocal_rank_fusion([vector_results, lexical_results])
        return fused[:request.top_k]
