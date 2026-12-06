import os
from dotenv import load_dotenv
from utils import timeit

load_dotenv()

HYBRID_ALPHA = float(os.getenv("HYBRID_ALPHA", "0.5"))

@timeit
def hybrid_fusion(results: list[dict], alpha: float = None) -> list[dict]:
    """
    Step 4: 混合排序 (Hybrid Fusion)
    对初步检索结果进行分数融合，结合dense和sparse分数
    
    公式: Score = α * dense_score + (1-α) * sparse_score
    
    Args:
        results: 初步检索结果列表（需包含dense_score和sparse_score）
        alpha: dense分数权重，默认从环境变量读取（建议0.5）
        
    Returns:
        混合排序后的结果列表
    """
    if not results:
        return []
    
    if alpha is None:
        alpha = HYBRID_ALPHA
    
    dense_scores = [r.get('dense_score', 0.0) for r in results]
    sparse_scores = [r.get('sparse_score', r.get('score', 0.0)) for r in results]
    
    dense_min = min(dense_scores) if dense_scores else 0.0
    dense_max = max(dense_scores) if dense_scores else 1.0
    sparse_min = min(sparse_scores) if sparse_scores else 0.0
    sparse_max = max(sparse_scores) if sparse_scores else 1.0
    
    dense_range = dense_max - dense_min if dense_max > dense_min else 1.0
    sparse_range = sparse_max - sparse_min if sparse_max > sparse_min else 1.0
    
    for r in results:
        dense_score = r.get('dense_score', 0.0)
        sparse_score = r.get('sparse_score', r.get('score', 0.0))
        
        dense_norm = (dense_score - dense_min) / dense_range
        sparse_norm = (sparse_score - sparse_min) / sparse_range
        
        r['hybrid_score'] = alpha * dense_norm + (1 - alpha) * sparse_norm
        r['dense_score_norm'] = dense_norm
        r['sparse_score_norm'] = sparse_norm
    
    sorted_results = sorted(results, key=lambda x: x['hybrid_score'], reverse=True)
    
    print(f"[INFO] Hybrid Fusion: alpha={alpha}, 结果数量={len(sorted_results)}")
    
    return sorted_results