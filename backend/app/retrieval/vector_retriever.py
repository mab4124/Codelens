import json
from sqlalchemy import text
from app.database.session import AsyncSession
from app.embeddings.base import EmbeddingProvider
from app.retrieval.models import SearchRequest, RetrievalResult

class VectorRetriever:
    def __init__(self, db: AsyncSession, embedding_provider: EmbeddingProvider):
        self.db = db
        self.embedding_provider = embedding_provider
    
    async def search(self, request: SearchRequest) -> list[RetrievalResult]:
        query_vec = await self.embedding_provider.embed_query(request.query)
        
        sql = """
        SELECT cc.id, 1 - (cc.embedding <=> :query_vec) as score,
               f.path, cs.qualified_name, cs.symbol_type,
               cs.start_line, cs.end_line, cs.source_code,
               f.language, f.repository_id
        FROM code_chunks cc
        JOIN code_symbols cs ON cc.symbol_id = cs.id
        JOIN files f ON cs.file_id = f.id
        WHERE f.repository_id = :repo_id
          AND cc.embedding IS NOT NULL
        """
        
        params = {
            "query_vec": str(query_vec),
            "repo_id": request.repository_id,
            "top_k": request.top_k
        }
        
        if request.language_filter:
            sql += " AND f.language = :lang "
            params["lang"] = request.language_filter
        if request.symbol_type_filter:
            sql += " AND cs.symbol_type = :sym_type "
            params["sym_type"] = request.symbol_type_filter
        if request.file_path_filter:
            sql += " AND f.path LIKE :path_filter "
            params["path_filter"] = f"%{request.file_path_filter}%"
            
        sql += """
        ORDER BY cc.embedding <=> :query_vec
        LIMIT :top_k
        """
        
        result = await self.db.execute(text(sql), params)
        rows = result.fetchall()
        
        results = []
        for row in rows:
            results.append(RetrievalResult(
                chunk_id=row.id,
                score=float(row.score),
                file_path=row.path,
                symbol=row.qualified_name,
                symbol_type=row.symbol_type,
                start_line=row.start_line,
                end_line=row.end_line,
                source_code=row.source_code,
                language=row.language,
                repository_id=row.repository_id
            ))
            
        return results
