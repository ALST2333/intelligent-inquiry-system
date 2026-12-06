"""
重建向量索引脚本
使用 bge-m3 模型为数据库中所有零件重新生成向量并写入 Qdrant
"""
import os
import sys
import time
import sqlite3

os.chdir(os.path.dirname(os.path.abspath(__file__)))

import dense_searcher
from utils import timeit

DB_PATH = "xunjia_new.db"
BATCH_SIZE = 100

@timeit
def rebuild_index():
    """重建向量索引"""
    print("=" * 60)
    print("重建向量索引 (使用 bge-m3 模型)")
    print("=" * 60)

    # 初始化Qdrant
    print("\n[1/4] 初始化Qdrant...")
    dense_searcher.init_qdrant()

    # 删除旧集合重建
    print("\n[2/4] 删除旧的parts集合...")
    try:
        dense_searcher.client.delete_collection("parts")
        print("  已删除旧集合")
        time.sleep(1)
    except Exception as e:
        print(f"  删除失败（可能不存在）: {e}")

    # 重新创建集合
    dense_searcher.ensure_collections()
    print("  已创建新集合")

    # 加载模型
    print("\n[3/4] 加载bge-m3模型...")
    dense_searcher.load_embedding_model()

    # 从数据库读取所有零件
    print("\n[4/4] 重新生成向量并写入Qdrant...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM part")
    total = cursor.fetchone()[0]
    print(f"  总记录数: {total}")

    cursor.execute("SELECT id, part_name FROM part")
    rows = cursor.fetchall()

    batch_count = 0
    total_indexed = 0
    start_time = time.time()

    for i in range(0, len(rows), BATCH_SIZE):
        batch = rows[i:i + BATCH_SIZE]
        points = []

        for part_id, part_name in batch:
            text = part_name if part_name else " "
            try:
                dense_vec, sparse_vec, colbert_vec = dense_searcher.get_embeddings(text)
                points.append({
                    "id": part_id,
                    "vector": {
                        "dense": dense_vec,
                        "colbert": colbert_vec,
                    },
                    "payload": {"text": text}
                })
            except Exception as e:
                print(f"  [WARN] part_id={part_id} 向量生成失败: {e}")

        if points:
            from qdrant_client.models import PointStruct
            point_structs = [
                PointStruct(id=p["id"], vector=p["vector"], payload=p["payload"])
                for p in points
            ]
            dense_searcher.client.upsert(
                collection_name="parts",
                points=point_structs
            )

        batch_count += 1
        total_indexed += len(points)
        elapsed = time.time() - start_time
        speed = total_indexed / elapsed if elapsed > 0 else 0
        eta = (total - total_indexed) / speed if speed > 0 else 0

        if batch_count % 5 == 0 or total_indexed >= total:
            print(f"  进度: {total_indexed}/{total} ({total_indexed/total*100:.1f}%) | "
                  f"速度: {speed:.1f}条/秒 | 已用时: {elapsed:.0f}s | 预计剩余: {eta:.0f}s")

    conn.close()

    elapsed = time.time() - start_time
    print(f"\n{'=' * 60}")
    print(f"✅ 向量索引重建完成!")
    print(f"  总记录数: {total_indexed}")
    print(f"  总耗时: {elapsed:.1f}秒")
    print(f"  平均速度: {total_indexed/elapsed:.1f}条/秒")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    rebuild_index()
