import time
import hashlib
from functools import wraps, lru_cache
from typing import Any, Callable, Optional

def timeit(func: Callable) -> Callable:
    """
    耗时统计装饰器
    用于记录函数执行时间，便于性能分析和调试
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        elapsed = end_time - start_time
        print(f"[TIMING] {func.__name__} 耗时: {elapsed:.4f}s")
        return result
    return wrapper

def async_timeit(func: Callable) -> Callable:
    """
    异步函数耗时统计装饰器
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        result = await func(*args, **kwargs)
        end_time = time.time()
        elapsed = end_time - start_time
        print(f"[TIMING] {func.__name__} 耗时: {elapsed:.4f}s")
        return result
    return wrapper

class SimpleCache:
    """
    简单缓存类，支持TTL过期策略
    """
    def __init__(self, maxsize: int = 128, ttl_seconds: int = 3600):
        self.cache = {}
        self.maxsize = maxsize
        self.ttl_seconds = ttl_seconds
        self.access_order = []
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        if key in self.cache:
            value, timestamp = self.cache[key]
            if time.time() - timestamp < self.ttl_seconds:
                self._update_access_order(key)
                return value
            else:
                del self.cache[key]
                if key in self.access_order:
                    self.access_order.remove(key)
        return None
    
    def set(self, key: str, value: Any):
        """设置缓存值"""
        if len(self.cache) >= self.maxsize:
            oldest = self.access_order.pop(0) if self.access_order else None
            if oldest in self.cache:
                del self.cache[oldest]
        
        self.cache[key] = (value, time.time())
        self._update_access_order(key)
    
    def _update_access_order(self, key: str):
        """更新访问顺序"""
        if key in self.access_order:
            self.access_order.remove(key)
        self.access_order.append(key)
    
    def clear(self):
        """清空缓存"""
        self.cache.clear()
        self.access_order.clear()
    
    def __contains__(self, key: str) -> bool:
        return key in self.cache

query_cache = SimpleCache(maxsize=512, ttl_seconds=3600)

def generate_part_key(part_id: int) -> str:
    """生成零件向量唯一键"""
    return f"part_{part_id}"

def generate_query_hash(query: str) -> str:
    """生成查询哈希值"""
    return hashlib.md5(query.encode('utf-8')).hexdigest()[:16]