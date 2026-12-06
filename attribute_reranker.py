import os
from dotenv import load_dotenv
from utils import timeit
import dense_searcher

load_dotenv()

ATTR_ALPHA = float(os.getenv("ATTR_ALPHA", "0.6"))

@timeit
def attribute_rerank(query_spec: str, query_desc: str, results: list[dict], part_data_map: dict, alpha: float = None, limit: int = 10) -> list[dict]:
    """
    Step 6: 属性加权重排 (Attribute Rerank)
    对精排结果计算属性相似度，综合规格和描述相似度
    
    公式: Final_Score = α * spec_similarity + (1-α) * desc_similarity
    
    Args:
        query_spec: 查询的规格型号
        query_desc: 查询的材质描述
        results: 精排后的结果列表
        part_data_map: 零件数据映射，key为part_id
        alpha: 规格相似度权重，默认从环境变量读取（建议0.6）
        limit: 返回结果数量，默认10
        
    Returns:
        属性重排后的最终结果列表
    """
    if not results:
        return []

    if alpha is None:
        alpha = ATTR_ALPHA

    # 当查询没有规格和描述时，保留之前的排序分数
    has_query_attrs = bool(query_spec and query_spec.strip()) or bool(query_desc and query_desc.strip())

    for r in results:
        if not has_query_attrs:
            # 查询无属性信息，保留精排/混合排序分数
            r['final_score'] = r.get('rerank_score', r.get('hybrid_score', r.get('dense_score', r.get('score', 0))))
            r['spec_similarity'] = 0.0
            r['desc_similarity'] = 0.0
            continue

        part_data = part_data_map.get(r['id'])
        if part_data:
            part_spec = part_data.get('specification', '')
            part_desc = part_data.get('description', '')

            spec_similarity = _compute_attribute_similarity(query_spec, part_spec)
            desc_similarity = _compute_attribute_similarity(query_desc, part_desc)

            final_score = alpha * spec_similarity + (1 - alpha) * desc_similarity
            r['final_score'] = final_score
            r['spec_similarity'] = spec_similarity
            r['desc_similarity'] = desc_similarity
        else:
            r['final_score'] = r.get('rerank_score', r.get('hybrid_score', r.get('dense_score', r.get('score', 0))))
    
    sorted_results = sorted(results, key=lambda x: x.get('final_score', 0), reverse=True)
    
    print(f"[INFO] 属性加权重排: alpha={alpha}, 输入{len(results)}条, 输出{min(limit, len(sorted_results))}条")
    
    return sorted_results[:limit]

def _compute_attribute_similarity(query_attr: str, part_attr: str) -> float:
    """
    计算属性相似度
    
    Args:
        query_attr: 查询属性
        part_attr: 零件属性
        
    Returns:
        属性相似度值
    """
    if not query_attr or not part_attr:
        return 0.0
    
    try:
        query_vec = dense_searcher.get_dense_embedding(query_attr)
        part_vec = dense_searcher.get_dense_embedding(part_attr)
        return _cosine_similarity(query_vec, part_vec)
    except Exception as e:
        print(f"[ERROR] 属性相似度计算失败: {e}")
        return _keyword_overlap(query_attr, part_attr)

def _cosine_similarity(v1: list[float], v2: list[float]) -> float:
    """
    计算余弦相似度
    
    Args:
        v1: 向量1
        v2: 向量2
        
    Returns:
        余弦相似度值
    """
    if len(v1) != len(v2):
        min_len = min(len(v1), len(v2))
        v1 = v1[:min_len]
        v2 = v2[:min_len]
    
    dot = sum(a * b for a, b in zip(v1, v2))
    mag1 = sum(a * a for a in v1) ** 0.5
    mag2 = sum(b * b for b in v2) ** 0.5
    
    if mag1 == 0 or mag2 == 0:
        return 0.0
    
    return dot / (mag1 * mag2)

def _keyword_overlap(query_attr: str, part_attr: str) -> float:
    """
    关键词重叠相似度（降级策略）
    
    Args:
        query_attr: 查询属性
        part_attr: 零件属性
        
    Returns:
        关键词重叠相似度
    """
    query_words = set(query_attr.split())
    part_words = set(part_attr.split())
    
    if not query_words or not part_words:
        return 0.0
    
    intersection = query_words.intersection(part_words)
    union = query_words.union(part_words)
    
    return len(intersection) / len(union)