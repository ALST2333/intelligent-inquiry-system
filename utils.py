"""通用工具模块。

说明：原始工程中该模块承载计时等辅助能力，整理仓库时未随包提供。
这里按调用点（`@timeit` 装饰器）补全一个最小实现：测量函数耗时并原样返回结果，
不改动被装饰函数的返回行为。
"""

import time
from functools import wraps


def timeit(func):
    """打印被装饰函数的执行耗时（毫秒），并原样返回其结果。"""

    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = (time.perf_counter() - start) * 1000
            print(f"[timeit] {func.__name__} 耗时 {elapsed:.1f} ms")

    return wrapper
