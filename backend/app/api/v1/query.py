import uuid
import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.logging import get_logger
from app.database.session import get_db
from app.retrieval.models import SearchRequest
from app.retrieval.hybrid_retriever import HybridRetriever
from app.retrieval.vector_retriever import VectorRetriever
from app.retrieval.lexical_retriever import LexicalRetriever
from app.embeddings.huggingface_provider import get_embedding_provider
from app.reranking.cross_encoder_reranker import get_reranker
from app.generation.context_builder import ContextBuilder
from app.generation.llm_provider import get_llm_provider
from app.generation.prompt_templates import SYSTEM_PROMPT, build_context_prompt

logger = get_logger(__name__)
settings = get_settings()
router = APIRouter(prefix="/query", tags=["query"])

class QueryRequest(BaseModel):
    repository_id: int
    question: str
    top_k: int = Field(default=8, ge=1, le=20)
    use_reranker: bool = True
    language_filter: Optional[str] = None

class CitationResponse(BaseModel):
    file_path: str
    symbol: str
    start_line: int
    end_line: int
    score: float

class QueryResponse(BaseModel):
    request_id: str
    question: str
    answer: str
    citations: list[CitationResponse]
    retrieval_method: str
    retrieved_count: int
    reranked_count: int
    latency_ms: float

@router.post("", response_model=QueryResponse)
async def query_repository(
    request: QueryRequest,
    db: AsyncSession = Depends(get_db)
):
    request_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    
    logger.info(f"[{request_id}] Query: {request.question[:80]}")
    
    # 1. Hybrid retrieval
    embedding_provider = get_embedding_provider()
    search_request = SearchRequest(
        repository_id=request.repository_id,
        query=request.question,
        top_k=settings.top_k_vector,
        language_filter=request.language_filter,
    )
    
    hybrid = HybridRetriever(db, embedding_provider)
    candidates = await hybrid.search(search_request)
    retrieved_count = len(candidates)
    
    # 2. Rerank
    if request.use_reranker and candidates:
        reranker = get_reranker()
        candidates = await reranker.rerank(request.question, candidates, top_k=request.top_k)
    else:
        candidates = candidates[:request.top_k]
    reranked_count = len(candidates)
    
    # 3. Build context
    context_builder = ContextBuilder()
    rag_context = context_builder.build(request.question, candidates)
    
    # 4. Generate answer
    user_prompt = build_context_prompt(request.question, rag_context.context_items)
    llm = get_llm_provider()
    llm_response = await llm.generate(SYSTEM_PROMPT, user_prompt)
    
    # 5. Build citations from top results
    citations = [
        CitationResponse(
            file_path=r.file_path,
            symbol=r.symbol,
            start_line=r.start_line,
            end_line=r.end_line,
            score=round(r.score, 4),
        )
        for r in candidates[:8]
    ]
    
    latency_ms = (time.time() - start_time) * 1000
    logger.info(f"[{request_id}] Done in {latency_ms:.0f}ms, {reranked_count} sources")
    
    return QueryResponse(
        request_id=request_id,
        question=request.question,
        answer=llm_response.content,
        citations=citations,
        retrieval_method="hybrid+rerank" if request.use_reranker else "hybrid",
        retrieved_count=retrieved_count,
        reranked_count=reranked_count,
        latency_ms=round(latency_ms, 2),
    )
