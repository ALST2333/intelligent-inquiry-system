import os
import re
import math
import pickle
from collections import defaultdict

class LocalEmbedding:
    def __init__(self, vocab_size=50000, vector_size=384):
        self.vocab_size = vocab_size
        self.vector_size = vector_size
        self.word_to_id = {}
        self.id_to_word = {}
        self.word_doc_count = defaultdict(int)
        self.total_docs = 0
        self.vocab = set()
        self._initialized = False
        
    def _tokenize(self, text):
        text = str(text).lower()
        words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+|\d+', text)
        return [w for w in words if len(w) >= 1]
    
    def build_vocab(self, documents):
        print(f"[INFO] 开始构建词汇表，文档数: {len(documents)}")
        word_freq = defaultdict(int)
        
        for doc in documents:
            tokens = self._tokenize(doc)
            unique_tokens = set(tokens)
            self.vocab.update(tokens)
            
            for token in tokens:
                word_freq[token] += 1
            for token in unique_tokens:
                self.word_doc_count[token] += 1
        
        self.total_docs = len(documents)
        
        sorted_words = sorted(word_freq.items(), key=lambda x: (-x[1], x[0]))[:self.vocab_size]
        
        self.word_to_id = {}
        self.id_to_word = {}
        
        for idx, (word, _) in enumerate(sorted_words):
            self.word_to_id[word] = idx
            self.id_to_word[idx] = word
        
        self._initialized = True
        print(f"[INFO] 词汇表构建完成，词汇数: {len(self.word_to_id)}")
    
    def _hash_vector(self, text):
        tokens = self._tokenize(text)
        vector = [0.0] * self.vector_size
        
        for token in tokens:
            h = hash(token)
            for i in range(4):
                idx = abs((h + i * 131) % self.vector_size)
                vector[idx] += 1.0
        
        norm = math.sqrt(sum(v*v for v in vector))
        if norm > 0:
            vector = [v/norm for v in vector]
        
        return vector
    
    def encode(self, text, return_dense=True, return_sparse=False):
        result = {}
        
        if return_dense:
            result['dense'] = self._hash_vector(text)
        
        if return_sparse:
            tokens = self._tokenize(text)
            indices = []
            values = []
            
            for token in tokens:
                if token in self.word_to_id:
                    idx = self.word_to_id[token]
                    if idx not in indices:
                        indices.append(idx)
                        idf = math.log((self.total_docs + 1) / (self.word_doc_count.get(token, 0) + 1)) + 1
                        values.append(idf)
            
            result['sparse'] = {'indices': indices, 'values': values}
        
        return result
    
    def save(self, path):
        os.makedirs(path, exist_ok=True)
        data = {
            'vocab_size': self.vocab_size,
            'vector_size': self.vector_size,
            'word_to_id': self.word_to_id,
            'id_to_word': self.id_to_word,
            'word_doc_count': dict(self.word_doc_count),
            'total_docs': self.total_docs,
            'vocab': list(self.vocab)
        }
        
        with open(os.path.join(path, 'local_embedding.pkl'), 'wb') as f:
            pickle.dump(data, f)
        
        print(f"[INFO] 本地嵌入模型已保存到: {path}")
    
    @classmethod
    def load(cls, path):
        with open(os.path.join(path, 'local_embedding.pkl'), 'rb') as f:
            data = pickle.load(f)
        
        model = cls(data['vocab_size'], data['vector_size'])
        model.word_to_id = data['word_to_id']
        model.id_to_word = data['id_to_word']
        model.word_doc_count = defaultdict(int, data['word_doc_count'])
        model.total_docs = data['total_docs']
        model.vocab = set(data['vocab'])
        model._initialized = True
        
        return model