from dataclasses import dataclass, field
from typing import Optional

@dataclass
class RetrievalResult:
    chunk_id: int
    score: float
    file_path: str
    symbol: str
    symbol_type: str
    start_line: int
    end_line: int
    source_code: str
    language: str
    repository_id: int
    metadata: dict = field(default_factory=dict)
    rrf_score: float = 0.0

@dataclass
class SearchRequest:
    repository_id: int
    query: str
    top_k: int = 20
    language_filter: Optional[str] = None
    symbol_type_filter: Optional[str] = None
    file_path_filter: Optional[str] = None
