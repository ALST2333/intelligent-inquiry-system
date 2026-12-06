from FlagEmbedding import BGEM3FlagModel

print("尝试加载bge-m3模型...")
model = BGEM3FlagModel('./bge-m3', use_fp16=False, device='cuda:0')
print("模型加载成功")

result = model.encode('测试', return_dense=True)
vec = result['dense_vec']
print(f"Dense向量维度: {len(vec)}")