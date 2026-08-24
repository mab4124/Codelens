from sqlalchemy import text
from app.database.session import AsyncSession
from app.retrieval.models import SearchRequest, RetrievalResult

class LexicalRetriever:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def search(self, request: SearchRequest) -> list[RetrievalResult]:
        sql = """
        WITH fts_search AS (
            SELECT cc.id, ts_rank(cs.fts_vector, plainto_tsquery('english', :query)) as score,
                   f.path, cs.qualified_name, cs.symbol_type,
                   cs.start_line, cs.end_line, cs.source_code,
                   f.language, f.repository_id
            FROM code_chunks cc
            JOIN code_symbols cs ON cc.symbol_id = cs.id
            JOIN files f ON cs.file_id = f.id
            WHERE f.repository_id = :repo_id
              AND cs.fts_vector @@ plainto_tsquery('english', :query)
        ),
        exact_search AS (
            SELECT cc.id, 1.0 as score,
                   f.path, cs.qualified_name, cs.symbol_type,
                   cs.start_line, cs.end_line, cs.source_code,
                   f.language, f.repository_id
            FROM code_chunks cc
            JOIN code_symbols cs ON cc.symbol_id = cs.id
            JOIN files f ON cs.file_id = f.id
            WHERE f.repository_id = :repo_id
              AND cs.qualified_name ILIKE :exact_query
        )
        SELECT * FROM (
            SELECT * FROM fts_search
            UNION
            SELECT * FROM exact_search
        ) AS combined
        """
        
        params = {
            "query": request.query,
            "exact_query": f"%{request.query}%",
            "repo_id": request.repository_id,
            "top_k": request.top_k
        }
        
        if request.language_filter:
            sql += " WHERE language = :lang "
            params["lang"] = request.language_filter
        elif request.symbol_type_filter:
            sql += " WHERE symbol_type = :sym_type "
            params["sym_type"] = request.symbol_type_filter
            
        sql += """
        ORDER BY score DESC
        LIMIT :top_k
        """
        
        result = await self.db.execute(text(sql), params)
        rows = result.fetchall()
        
        # Deduplicate
        seen = set()
        results = []
        for row in rows:
            if row.id in seen:
                continue
            seen.add(row.id)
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
            
        return results[:request.top_k]
