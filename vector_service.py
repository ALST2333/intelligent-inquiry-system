import os
from dotenv import load_dotenv
from utils import timeit, query_cache, generate_query_hash
import query_parser
import dense_searcher
import hybrid_fusion
import reranker
import attribute_reranker

load_dotenv()

DENSE_TOP_K = int(os.getenv("DENSE_TOP_K", "100"))
RERANK_TOP_K = int(os.getenv("RERANK_TOP_K", "20"))
FINAL_TOP_K = int(os.getenv("FINAL_TOP_K", "10"))

@timeit
def search_parts(query: str, part_data_map: dict, limit: int = None) -> tuple[list[dict], dict, str]:
    """
    完整的9步智能检索流程
    
    Step 1: 查询解析 (LLM) - 提取Name、Specification、Description
    Step 2: 名称标准化 (LLM) - 提取核心词
    Step 3: 初步检索 (Dense Search) - Top K=100
    Step 4: 混合排序 (Hybrid Fusion) - 分数融合
    Step 5: 交叉编码器精排 (Rerank) - Top K=20
    Step 6: 属性加权重排 (Attribute Rerank) - Top K=10
    Step 7: 结果输出 - 返回完整字段信息
    Step 8: 耗时统计 - 每个阶段打印执行时间
    Step 9: 异常处理 - 模型调用、空值、向量库幂等创建
    
    Args:
        query: 用户输入的查询文本
        part_data_map: 零件数据映射，key为part_id
        limit: 最终返回结果数量，默认从环境变量读取
        
    Returns:
        (最终结果列表, 解析后的查询, 标准化名称)
    """
    if limit is None:
        limit = FINAL_TOP_K
    
    cache_key = generate_query_hash(query)
    cached_result = query_cache.get(cache_key)
    if cached_result:
        print(f"[INFO] 命中缓存: {query}")
        return cached_result
    
    print(f"[INFO] 开始智能检索: {query}")
    
    parsed_query = query_parser.parse_query(query)
    name = parsed_query.get('Name', query)
    specification = parsed_query.get('Specification', '')
    description = parsed_query.get('Description', '')
    
    print(f"[INFO] Step 1 - 查询解析完成: Name={name}, Specification={specification}, Description={description}")
    
    normalized_name = query_parser.normalize_name(name)
    
    print(f"[INFO] Step 2 - 名称标准化完成: {normalized_name}")
    
    step3_results = dense_searcher.dense_search(normalized_name, dense_searcher.PART_COLLECTION, limit=DENSE_TOP_K)
    
    print(f"[INFO] Step 3 - Dense检索完成: {len(step3_results)}条候选")
    
    step4_results = hybrid_fusion.hybrid_fusion(step3_results)
    
    print(f"[INFO] Step 4 - 混合排序完成: {len(step4_results)}条")
    
    step5_results = reranker.cross_encoder_rerank(normalized_name, step4_results, part_data_map, limit=RERANK_TOP_K)
    
    print(f"[INFO] Step 5 - CrossEncoder精排完成: {len(step5_results)}条")
    
    step6_results = attribute_reranker.attribute_rerank(
        specification, 
        description, 
        step5_results, 
        part_data_map, 
        limit=limit
    )
    
    print(f"[INFO] Step 6 - 属性加权重排完成: {len(step6_results)}条")
    
    query_cache.set(cache_key, (step6_results, parsed_query, normalized_name))
    
    print(f"[INFO] Step 7 - 结果输出完成，共{len(step6_results)}条")
    
    return step6_results, parsed_query, normalized_name

def init_vector_service():
    """
    初始化向量服务
    
    Returns:
        是否初始化成功
    """
    print("[INFO] 初始化向量服务...")
    dense_searcher.init_qdrant()
    print("[INFO] 向量服务初始化完成")
    return True

def upsert_part_vector(part_id: int, text: str):
    """
    单条插入/更新零件向量
    
    Args:
        part_id: 零件ID
        text: 向量文本
    """
    dense_searcher.upsert_vector(part_id, text)

def batch_upsert_part_vectors(part_list: list[tuple[int, str]], batch_size: int = 500):
    """
    批量插入零件向量
    
    Args:
        part_list: (part_id, text)元组列表
        batch_size: 每批处理数量，默认500
    """
    dense_searcher.batch_upsert_vectors(dense_searcher.PART_COLLECTION, part_list, batch_size)

def delete_part_vector(part_id: int):
    """
    删除零件向量
    
    Args:
        part_id: 零件ID
    """
    dense_searcher.delete_vector(part_id)