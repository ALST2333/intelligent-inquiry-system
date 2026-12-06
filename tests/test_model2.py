from sentence_transformers import SentenceTransformer

print("尝试加载sentence-transformers模型...")
model = SentenceTransformer('all-MiniLM-L6-v2', device='cuda:0')
print("模型加载成功")

embedding = model.encode('测试')
print(f"向量维度: {len(embedding)}")

model.save('./bge-m3')
print("模型已保存到 ./bge-m3")