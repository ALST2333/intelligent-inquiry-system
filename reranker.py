import os
from dotenv import load_dotenv
from utils import timeit

load_dotenv()

reranker_model = None
RERANKER_MODEL_PATH = os.getenv("RERANKER_MODEL_PATH", "./bge-reranker-v2-m3")
DEVICE = os.getenv("DEVICE", "cuda:0")

@timeit
def load_reranker_model():
    """
    加载交叉编码器精排模型
    优先从本地路径加载，支持GPU加速
    """
    global reranker_model
    if reranker_model is not None:
        return True
    
    print(f"[INFO] 开始加载精排模型，设备: {DEVICE}")
    
    local_model_path = RERANKER_MODEL_PATH
    use_local = os.path.exists(local_model_path) and os.path.isdir(local_model_path)
    
    if use_local:
        print(f"[INFO] 使用本地模型路径: {local_model_path}")
        try:
            from sentence_transformers import CrossEncoder
            reranker_model = CrossEncoder(local_model_path, device=DEVICE)
            print(f"[INFO] 成功加载精排模型")
            return True
        except Exception as e:
            print(f"[WARN] 精排模型加载失败，降级为余弦相似度: {e}")
    else:
        print(f"[WARN] 本地模型路径不存在: {local_model_path}，降级为余弦相似度")
    
    return False

@timeit
def cross_encoder_rerank(query: str, results: list[dict], part_data_map: dict, limit: int = 20) -> list[dict]:
    """
    Step 5: 交叉编码器精排 (Rerank)
    使用CrossEncoder对混合排序后的结果进行精排
    
    Args:
        query: 查询的标准化Name
        results: 混合排序后的结果列表
        part_data_map: 零件数据映射，key为part_id
        limit: 返回数量，默认20
        
    Returns:
        精排后的结果列表
    """
    if not results:
        return []
    
    if reranker_model is None:
        load_reranker_model()
    
    try:
        if reranker_model is not None:
            pairs = [(query, part_data_map[r['id']]['part_name']) for r in results]
            scores = reranker_model.predict(pairs)
            
            for i, r in enumerate(results):
                r['rerank_score'] = float(scores[i])
        else:
            for r in results:
                r['rerank_score'] = r.get('hybrid_score', r.get('score', 0.0))
        
        sorted_results = sorted(results, key=lambda x: x['rerank_score'], reverse=True)
        
        print(f"[INFO] CrossEncoder精排: 输入{len(results)}条, 输出{min(limit, len(sorted_results))}条")
        
        return sorted_results[:limit]
        
    except Exception as e:
        print(f"[ERROR] 精排失败，返回原始结果: {e}")
        return results[:limit]