"""测试 bge-m3 模型加载"""
import os
os.environ['CUDA_VISIBLE_DEVICES'] = '-1'

print('测试加载 bge-m3 模型...')
try:
    from FlagEmbedding import BGEM3FlagModel
    model = BGEM3FlagModel('./bge-m3', use_fp16=False)
    print('BGEM3FlagModel 加载成功！')
    result = model.encode(['测试句子'], return_dense=True, return_sparse=True, return_colbert_vecs=True)
    dense = result['dense_vecs'][0]
    sparse = result['lexical_weights'][0]
    colbert = result['colbert_vecs'][0]
    print(f'Dense向量维度: {dense.shape}')
    print(f'Sparse向量非零数: {len(sparse)}')
    print(f'ColBERT向量数: {len(colbert)}')
    print('模型验证通过！')
except Exception as e:
    print(f'BGEM3FlagModel加载失败: {e}')
    print('尝试sentence_transformers...')
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer('./bge-m3')
        vec = model.encode(['测试'])
        print(f'SentenceTransformer 加载成功！向量维度: {vec.shape}')
    except Exception as e2:
        print(f'sentence_transformers也失败: {e2}')
