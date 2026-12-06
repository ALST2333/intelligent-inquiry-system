import os
import time
import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, SparseVector, NamedVector, SparseVectorParams
from dotenv import load_dotenv
from utils import timeit

load_dotenv()

PART_COLLECTION = "parts"
SUPPLIER_COLLECTION = "suppliers"

client = None
embed_model = None
DEVICE = os.getenv("DEVICE", "cuda:0")

DENSE_VECTOR_SIZE = 1024
SPARSE_VECTOR_SIZE = 20000
COLBERT_VECTOR_SIZE = 128
COLBERT_MAX_SEQ_LEN = 512

EMBED_MODEL_PATH = os.getenv("EMBED_MODEL_PATH", "./bge-m3")
FALLBACK_MODEL_NAME = "all-MiniLM-L6-v2"

def init_qdrant() -> bool:
    global client
    try:
        qdrant_path = os.getenv("QDRANT_PATH")
        if qdrant_path:
            os.makedirs(qdrant_path, exist_ok=True)
            client = QdrantClient(path=qdrant_path)
            print(f"[INFO] 成功连接Qdrant (本地文件模式): {qdrant_path}")
        else:
            qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
            client = QdrantClient(url=qdrant_url)
            print(f"[INFO] 成功连接Qdrant: {qdrant_url}")
        ensure_collections()
        return True
    except Exception as e:
        print(f"[WARN] Qdrant服务不可用，使用内存模式: {e}")
        client = QdrantClient(":memory:")
        ensure_collections()
        return True

def ensure_collections():
    if client is None:
        return
    try:
        collections = client.get_collections().collections
        collection_names = [c.name for c in collections]
        
        if PART_COLLECTION not in collection_names:
            client.create_collection(
                collection_name=PART_COLLECTION,
                vectors_config={
                    "dense": VectorParams(size=DENSE_VECTOR_SIZE, distance=Distance.COSINE),
                    "colbert": VectorParams(size=COLBERT_VECTOR_SIZE, distance=Distance.COSINE),
                }
            )
            print(f"[INFO] 创建集合: {PART_COLLECTION} (包含dense+colbert向量)")
        
        if SUPPLIER_COLLECTION not in collection_names:
            client.create_collection(
                collection_name=SUPPLIER_COLLECTION,
                vectors_config={
                    "dense": VectorParams(size=DENSE_VECTOR_SIZE, distance=Distance.COSINE),
                }
            )
            print(f"[INFO] 创建集合: {SUPPLIER_COLLECTION}")
            
    except Exception as e:
        print(f"[ERROR] 集合初始化失败: {e}")

@timeit
def load_embedding_model():
    global embed_model
    if embed_model is not None:
        return True
    
    print(f"[INFO] 开始加载嵌入模型，设备: {DEVICE}")
    
    local_model_path = EMBED_MODEL_PATH
    use_local = os.path.exists(local_model_path) and os.path.isdir(local_model_path)
    
    if use_local:
        print(f"[INFO] 使用本地模型路径: {local_model_path}")
        try:
            from FlagEmbedding import BGEM3FlagModel
            embed_model = BGEM3FlagModel(local_model_path, use_fp16=False, device=DEVICE)
            print(f"[INFO] 成功加载BGEM3FlagModel (支持dense+sparse+colbert)")
            ensure_collections()
            return True
        except Exception as e:
            print(f"[WARN] BGEM3FlagModel加载失败: {e}")
            try:
                from sentence_transformers import SentenceTransformer
                embed_model = SentenceTransformer(local_model_path, device=DEVICE)
                print(f"[INFO] 成功加载sentence_transformers模型")
                ensure_collections()
                return True
            except Exception as e2:
                print(f"[WARN] sentence_transformers加载失败: {e2}")
    
    print(f"[INFO] 使用本地TF-IDF嵌入模型")
    from local_embedding import LocalEmbedding
    
    pickle_path = os.path.join(EMBED_MODEL_PATH, 'local_embedding.pkl')
    if os.path.exists(pickle_path):
        embed_model = LocalEmbedding.load(EMBED_MODEL_PATH)
        print(f"[INFO] 成功加载本地嵌入模型，词汇数: {len(embed_model.word_to_id)}")
    else:
        embed_model = LocalEmbedding(vocab_size=SPARSE_VECTOR_SIZE, vector_size=DENSE_VECTOR_SIZE)
        print(f"[INFO] 创建新的本地嵌入模型")
    
    ensure_collections()
    return True

@timeit
def get_embeddings(text: str) -> tuple:
    """
    生成dense、sparse、colbert三种向量（支持BGEM3FlagModel）

    Args:
        text: 输入文本

    Returns:
        (dense_vector, sparse_vector, colbert_vector)
        - dense_vector: list[float]，长度1024
        - sparse_vector: dict {"indices": list[int], "values": list[float]}
        - colbert_vector: list[float]，长度128（取首个token向量作为代表）
    """
    load_embedding_model()
    if not text:
        text = " "

    # 无模型时的降级方案
    if embed_model is None:
        dense = _generate_fallback_vector(text, DENSE_VECTOR_SIZE)
        sparse = _generate_fallback_sparse(text, SPARSE_VECTOR_SIZE)
        colbert = _generate_fallback_vector(text, COLBERT_VECTOR_SIZE)
        return dense, sparse, colbert

    try:
        # 判断是否为 bge-m3 类模型（BGEM3FlagModel实际类名为M3Embedder）
        # 通过检查是否能返回 sparse 向量来区分
        model_type = type(embed_model).__name__
        is_bge_m3 = any(kw in model_type for kw in ['M3', 'BGE', 'FlagModel', 'FlagEmbedding'])

        if is_bge_m3:
            # bge-m3: 传入列表，返回字典包含dense_vecs/lexical_weights/colbert_vecs
            result = embed_model.encode(
                [text],
                return_dense=True,
                return_sparse=True,
                return_colbert_vecs=True
            )

            # 兼容性检查：确保返回的是字典格式
            if not isinstance(result, dict) or 'dense_vecs' not in result:
                # 非 bge-m3 格式，走通用路径
                embeddings = embed_model.encode(text)
                dense = embeddings.tolist() if hasattr(embeddings, 'tolist') else list(embeddings)
                sparse = _generate_fallback_sparse(text, SPARSE_VECTOR_SIZE)
                colbert = _generate_fallback_vector(text, COLBERT_VECTOR_SIZE)
                return dense, sparse, colbert

            # Dense向量: numpy array (1, 1024) -> list[float]
            dense_arr = result['dense_vecs'][0]
            dense = dense_arr.tolist() if hasattr(dense_arr, 'tolist') else list(dense_arr)

            # Sparse向量: lexical_weights[0] 是 {token_id: weight} 字典
            # 转换为 Qdrant 需要的 {"indices": [...], "values": [...]} 格式
            lexical_weights = result['lexical_weights'][0]
            if isinstance(lexical_weights, dict):
                sparse_indices = [int(k) for k in lexical_weights.keys()]
                sparse_values = [float(v) for v in lexical_weights.values()]
            else:
                sparse_indices = []
                sparse_values = []
            sparse = {"indices": sparse_indices, "values": sparse_values}

            # ColBERT向量: (1, seq_len, 128) -> 取首个token向量 (128,)
            colbert_arr = result['colbert_vecs'][0]
            if hasattr(colbert_arr, 'cpu'):
                colbert_arr = colbert_arr.cpu()
            # 取第一个token的向量作为代表向量
            if hasattr(colbert_arr, 'shape') and len(colbert_arr.shape) >= 2:
                colbert = colbert_arr[0].tolist() if hasattr(colbert_arr[0], 'tolist') else list(colbert_arr[0])
            elif isinstance(colbert_arr, list) and len(colbert_arr) > 0:
                first_vec = colbert_arr[0]
                colbert = first_vec.tolist() if hasattr(first_vec, 'tolist') else list(first_vec)
            else:
                colbert = _generate_fallback_vector(text, COLBERT_VECTOR_SIZE)

            # 确保colbert维度为128
            if len(colbert) > COLBERT_VECTOR_SIZE:
                colbert = colbert[:COLBERT_VECTOR_SIZE]
            elif len(colbert) < COLBERT_VECTOR_SIZE:
                colbert = colbert + [0.0] * (COLBERT_VECTOR_SIZE - len(colbert))

            return dense, sparse, colbert
        else:
            # sentence_transformers 或其他模型：仅返回dense向量
            embeddings = embed_model.encode(text)
            dense = embeddings.tolist() if hasattr(embeddings, 'tolist') else list(embeddings)
            sparse = _generate_fallback_sparse(text, SPARSE_VECTOR_SIZE)
            colbert = _generate_fallback_vector(text, COLBERT_VECTOR_SIZE)
            return dense, sparse, colbert

    except Exception as e:
        print(f"[ERROR] 生成向量失败: {e}")
        dense = _generate_fallback_vector(text, DENSE_VECTOR_SIZE)
        sparse = _generate_fallback_sparse(text, SPARSE_VECTOR_SIZE)
        colbert = _generate_fallback_vector(text, COLBERT_VECTOR_SIZE)
        return dense, sparse, colbert

def get_dense_embedding(text: str) -> list[float]:
    """仅获取dense向量"""
    dense, _, _ = get_embeddings(text)
    return dense

def _generate_fallback_vector(text: str, size: int) -> list[float]:
    bytes_text = text.encode("utf-8")
    vector = [(bytes_text[i % len(bytes_text)] - 128) / 128.0 for i in range(size)]
    magnitude = sum(v * v for v in vector) ** 0.5
    if magnitude > 0:
        vector = [v / magnitude for v in vector]
    return vector

def _generate_fallback_sparse(text: str, size: int) -> dict:
    words = text.split()
    indices = []
    values = []
    
    for word in words[:100]:
        word_hash = abs(hash(word)) % size
        if word_hash not in indices:
            indices.append(word_hash)
            values.append(1.0 / len(words))
    
    return {"indices": indices, "values": values}

@timeit
def dense_search(query: str, collection_name: str = PART_COLLECTION, limit: int = 100) -> list[dict]:
    """
    Dense向量检索
    
    Args:
        query: 查询文本
        collection_name: 集合名称
        limit: 返回数量
        
    Returns:
        检索结果列表，包含id、score、text
    """
    if client is None:
        init_qdrant()
    if client is None:
        return []
    
    try:
        query_vector = get_dense_embedding(query)
        
        results = client.search(
            collection_name=collection_name,
            query_vector=NamedVector(name="dense", vector=query_vector),
            limit=limit,
            with_payload=True
        )
        
        result_list = [{
            "id": r.id, 
            "score": r.score, 
            "text": r.payload.get("text", ""),
            "dense_score": r.score
        } for r in results]
        
        if embed_model is None and len(result_list) == 0:
            print(f"[INFO] 使用hash向量检索无结果，尝试关键词匹配")
            result_list = keyword_search(query, collection_name, limit)
        
        return result_list
        
    except Exception as e:
        print(f"[ERROR] Dense检索失败，尝试关键词匹配: {e}")
        return keyword_search(query, collection_name, limit)

def keyword_search(query: str, collection_name: str = PART_COLLECTION, limit: int = 100) -> list[dict]:
    """
    关键词匹配检索（fallback方案）
    当没有嵌入模型时，使用payload中的text进行关键词匹配
    
    Args:
        query: 查询文本
        collection_name: 集合名称
        limit: 返回数量
        
    Returns:
        检索结果列表，包含id、score、text
    """
    if client is None:
        init_qdrant()
    if client is None:
        return []
    
    try:
        query_words = query.lower().split()
        
        results = client.scroll(
            collection_name=collection_name,
            limit=min(limit * 5, 500),
            with_payload=True
        )
        
        matched = []
        for point in results[0]:
            text = point.payload.get("text", "").lower()
            score = sum(1 for word in query_words if word in text) / max(len(query_words), 1)
            
            if score > 0:
                matched.append({
                    "id": point.id,
                    "score": score,
                    "text": point.payload.get("text", ""),
                    "dense_score": score,
                    "sparse_score": score
                })
        
        matched.sort(key=lambda x: x["score"], reverse=True)
        return matched[:limit]
        
    except Exception as e:
        print(f"[ERROR] 关键词搜索失败: {e}")
        return []

@timeit
def hybrid_search(query: str, collection_name: str = PART_COLLECTION, limit: int = 100) -> list[dict]:
    """
    混合检索（Dense + Sparse）
    同时使用dense和sparse向量进行检索
    
    Args:
        query: 查询文本
        collection_name: 集合名称
        limit: 返回数量
        
    Returns:
        检索结果列表，包含id、dense_score、sparse_score、text
    """
    if client is None:
        init_qdrant()
    if client is None:
        return []
    
    try:
        dense_vec, sparse_vec, _ = get_embeddings(query)
        
        results = client.search(
            collection_name=collection_name,
            query_vector=[
                NamedVector(name="dense", vector=dense_vec),
                sparse_vec
            ],
            limit=limit,
            with_payload=True
        )
        
        return [{
            "id": r.id,
            "score": r.score,
            "dense_score": r.score,
            "sparse_score": r.score,
            "text": r.payload.get("text", "")
        } for r in results]
        
    except Exception as e:
        print(f"[ERROR] Hybrid检索失败，降级为Dense检索: {e}")
        return dense_search(query, collection_name, limit)

def batch_upsert_vectors(collection_name: str, part_list: list[tuple[int, str]], batch_size: int = 500):
    """
    批量插入向量（包含dense、sparse、colbert三种）
    
    Args:
        collection_name: 集合名称
        part_list: (part_id, text)元组列表
        batch_size: 每批处理数量
    """
    if client is None:
        init_qdrant()
    if client is None:
        return
    
    try:
        load_embedding_model()
        
        for i in range(0, len(part_list), batch_size):
            batch = part_list[i:i + batch_size]
            points = []
            
            for part_id, text in batch:
                dense_vec, sparse_vec, colbert_vec = get_embeddings(text)
                
                points.append(PointStruct(
                    id=part_id,
                    vector={
                        "dense": dense_vec,
                        "colbert": colbert_vec,
                    },
                    payload={"text": text}
                ))
            
            if points:
                start = time.time()
                client.upsert(collection_name=collection_name, points=points)
                elapsed = time.time() - start
                print(f"[INFO] 批量插入 {len(points)} 条向量，耗时 {elapsed:.2f}s")
        
        print(f"[INFO] 完成批量插入，共 {len(part_list)} 条")
        
    except Exception as e:
        print(f"[ERROR] 批量插入向量失败: {e}")

def upsert_vector(part_id: int, text: str):
    """单条插入/更新向量"""
    if client is None:
        init_qdrant()
    if client is None:
        return
    
    try:
        dense_vec, sparse_vec, colbert_vec = get_embeddings(text)
        
        client.upsert(
            collection_name=PART_COLLECTION,
            points=[PointStruct(
                id=part_id,
                vector={
                    "dense": dense_vec,
                    "colbert": colbert_vec,
                },
                payload={"text": text}
            )]
        )
        
    except Exception as e:
        print(f"[ERROR] 插入向量失败: {e}")

def delete_vector(part_id: int):
    """删除向量"""
    if client is None:
        return
    
    try:
        client.delete(
            collection_name=PART_COLLECTION,
            points_selector=[part_id]
        )
        
    except Exception as e:
        print(f"[ERROR] 删除向量失败: {e}")