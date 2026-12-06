"""
重建向量索引脚本（优化版 - 批量编码）
使用 bge-m3 模型批量编码，大幅提升速度
"""
import os
import sys
import time
import sqlite3

# 禁用输出缓冲
sys.stdout.reconfigure(line_buffering=True)

os.chdir(os.path.dirname(os.path.abspath(__file__)))

import dense_searcher
from qdrant_client.models import PointStruct

DB_PATH = "xunjia_new.db"
BATCH_SIZE = 64  # bge-m3 批量编码大小

def rebuild_index_fast():
    """使用批量编码重建向量索引"""
    print("=" * 60)
    print("重建向量索引 (批量编码优化版)")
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
    embed_model = dense_searcher.embed_model

    # 从数据库读取所有零件
    print("\n[4/4] 批量生成向量并写入Qdrant...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM part")
    total = cursor.fetchone()[0]
    print(f"  总记录数: {total}")

    cursor.execute("SELECT id, part_name FROM part")
    rows = cursor.fetchall()

    total_indexed = 0
    start_time = time.time()

    for i in range(0, len(rows), BATCH_SIZE):
        batch = rows[i:i + BATCH_SIZE]
        batch_ids = [r[0] for r in batch]
        batch_texts = [r[1] if r[1] else " " for r in batch]

        try:
            # 批量编码：一次性传入所有文本
            result = embed_model.encode(
                batch_texts,
                return_dense=True,
                return_sparse=True,
                return_colbert_vecs=True
            )

            dense_vecs = result['dense_vecs']
            colbert_vecs = result['colbert_vecs']

            points = []
            for j, part_id in enumerate(batch_ids):
                dense = dense_vecs[j].tolist() if hasattr(dense_vecs[j], 'tolist') else list(dense_vecs[j])

                # ColBERT: 取首个token向量
                colbert_arr = colbert_vecs[j]
                if hasattr(colbert_arr, 'cpu'):
                    colbert_arr = colbert_arr.cpu()
                if hasattr(colbert_arr, 'shape') and len(colbert_arr.shape) >= 2:
                    colbert = colbert_arr[0].tolist() if hasattr(colbert_arr[0], 'tolist') else list(colbert_arr[0])
                else:
                    colbert = [0.0] * 128

                # 确保colbert维度为128
                if len(colbert) > 128:
                    colbert = colbert[:128]
                elif len(colbert) < 128:
                    colbert = colbert + [0.0] * (128 - len(colbert))

                points.append(PointStruct(
                    id=part_id,
                    vector={
                        "dense": dense,
                        "colbert": colbert,
                    },
                    payload={"text": batch_texts[j]}
                ))

            if points:
                dense_searcher.client.upsert(
                    collection_name="parts",
                    points=points
                )

            total_indexed += len(points)
            elapsed = time.time() - start_time
            speed = total_indexed / elapsed if elapsed > 0 else 0
            eta = (total - total_indexed) / speed if speed > 0 else 0

            if (i // BATCH_SIZE) % 10 == 0 or total_indexed >= total:
                print(f"  进度: {total_indexed}/{total} ({total_indexed/total*100:.1f}%) | "
                      f"速度: {speed:.1f}条/秒 | 已用时: {elapsed:.0f}s | 预计剩余: {eta:.0f}s")

        except Exception as e:
            print(f"  [ERROR] 批次 {i}-{i+len(batch)} 失败: {e}")
            # 逐条降级处理
            for part_id, text in zip(batch_ids, batch_texts):
                try:
                    dense, _, colbert = dense_searcher.get_embeddings(text)
                    dense_searcher.client.upsert(
                        collection_name="parts",
                        points=[PointStruct(
                            id=part_id,
                            vector={"dense": dense, "colbert": colbert},
                            payload={"text": text}
                        )]
                    )
                    total_indexed += 1
                except Exception as e2:
                    print(f"    [WARN] part_id={part_id} 失败: {e2}")

    conn.close()

    elapsed = time.time() - start_time
    print(f"\n{'=' * 60}")
    print(f"向量索引重建完成!")
    print(f"  总记录数: {total_indexed}")
    print(f"  总耗时: {elapsed:.1f}秒")
    print(f"  平均速度: {total_indexed/elapsed:.1f}条/秒")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    rebuild_index_fast()
