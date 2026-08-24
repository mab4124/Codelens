from collections import defaultdict
from app.retrieval.models import RetrievalResult

def reciprocal_rank_fusion(
    result_lists: list[list[RetrievalResult]],
    k: int = 60,
) -> list[RetrievalResult]:
    """
    RRF score = sum(1 / (k + rank_i)) for each list
    Deduplicates by chunk_id.
    Returns sorted by rrf_score desc.
    """
    scores = defaultdict(float)
    chunk_map = {}
    
    for result_list in result_lists:
        for rank, result in enumerate(result_list, 1):
            chunk_id = result.chunk_id
            if chunk_id not in chunk_map:
                chunk_map[chunk_id] = result
            scores[chunk_id] += 1.0 / (k + rank)
            
    fused_results = []
    for chunk_id, rrf_score in scores.items():
        result = chunk_map[chunk_id]
        result.rrf_score = rrf_score
        fused_results.append(result)
        
    return sorted(fused_results, key=lambda x: x.rrf_score, reverse=True)
