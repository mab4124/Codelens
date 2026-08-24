from dataclasses import dataclass
from app.retrieval.models import RetrievalResult

@dataclass
class ContextItem:
    file_path: str
    symbol: str
    symbol_type: str
    start_line: int
    end_line: int
    source_code: str
    score: float

@dataclass
class RAGContext:
    query: str
    context_items: list[ContextItem]
    total_tokens_estimate: int

class ContextBuilder:
    MAX_CONTEXT_TOKENS = 6000
    
    def build(self, query: str, results: list[RetrievalResult]) -> RAGContext:
        context_items = []
        total_tokens = 0
        
        for result in results:
            # Rough estimate: 1 token = 4 characters
            tokens_estimate = len(result.source_code) // 4
            
            if total_tokens + tokens_estimate > self.MAX_CONTEXT_TOKENS:
                break
                
            context_items.append(ContextItem(
                file_path=result.file_path,
                symbol=result.symbol,
                symbol_type=result.symbol_type,
                start_line=result.start_line,
                end_line=result.end_line,
                source_code=result.source_code,
                score=result.score
            ))
            
            total_tokens += tokens_estimate
            
        return RAGContext(
            query=query,
            context_items=context_items,
            total_tokens_estimate=total_tokens
        )
