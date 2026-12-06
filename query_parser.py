import json
import requests
import os
from dotenv import load_dotenv
from utils import timeit

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5-coder:7b-instruct-q4_K_M")

@timeit
def parse_query(query: str) -> dict:
    """
    Step 1: 查询解析 (LLM)
    从用户输入中提取物资的核心信息，解析为JSON格式
    
    Args:
        query: 用户输入的查询文本
        
    Returns:
        解析后的字典，包含Name、Specification、Description三个字段
    """
    prompt = """请严格将用户输入解析为 JSON 格式。
输出格式必须严格为：{"Name": "核心名称", "Specification": "规格型号", "Description": "材质描述"}

# 任务说明
从用户输入中提取物资的核心信息。

# 字段定义
- Name: 核心名称（如：闸阀、弯头）
- Specification: 规格型号（如：PN25、DN20）
- Description: 材质或额外描述

# 重要规则
1. 只输出 JSON，不要有任何解释。
2. 必须包含 Name、Specification、Description 三个字段。
3. 如果没有对应内容，使用空字符串 ""。
4. Name 只能是单一核心词。

用户输入：""" + query

    response = _call_ollama(prompt)
    try:
        start = response.find('{')
        end = response.rfind('}') + 1
        if start >= 0 and end > start:
            return json.loads(response[start:end])
    except Exception as e:
        print(f"[ERROR] JSON解析失败: {e}")

    return {"Name": query, "Specification": "", "Description": ""}

@timeit
def normalize_name(name: str) -> str:
    """
    Step 2: 名称标准化 (LLM)
    提取本质名称，剥离修饰词，避免语义偏差
    
    Args:
        name: 物资名称
        
    Returns:
        标准化后的单一核心词
    """
    prompt = """提取以下物资名称中最本质、最通用的单一核心词（剥离修饰词）。
只输出核心词本身，不要输出任何JSON、引号或解释。

示例：
输入：法兰闸阀 -> 闸阀
输入：304不锈钢弯头 -> 弯头
输入：碳钢对焊法兰 -> 法兰

输入：""" + name

    response = _call_ollama(prompt, timeout=10)
    if response:
        return response.strip()

    return _fallback_normalize(name)

def _call_ollama(prompt: str, model: str = None, timeout: int = 30) -> str:
    """
    调用Ollama LLM API
    
    Args:
        prompt: 提示词
        model: 模型名称，默认为环境变量配置
        timeout: 请求超时时间
        
    Returns:
        LLM返回的响应文本
    """
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": model or LLM_MODEL, "prompt": prompt, "stream": False},
            timeout=timeout
        )
        if response.status_code == 200:
            return response.json().get("response", "")
        print(f"[WARN] Ollama返回状态码: {response.status_code}")
        return ""
    except requests.exceptions.Timeout:
        print(f"[WARN] Ollama请求超时")
        return ""
    except requests.exceptions.ConnectionError:
        print(f"[WARN] Ollama连接失败，请检查Ollama服务是否启动")
        return ""
    except Exception as e:
        print(f"[ERROR] Ollama调用失败: {e}")
        return ""

def _fallback_normalize(name: str) -> str:
    """
    关键词匹配降级策略
    当LLM不可用时，使用预设的关键词映射进行名称标准化
    
    Args:
        name: 物资名称
        
    Returns:
        标准化后的核心词
    """
    fallback_map = {
        '法兰': ['法兰', '对焊法兰', '平焊法兰', '盲法兰'],
        '闸阀': ['闸阀', '阀', '阀门'],
        '弯头': ['弯头', '弯管'],
        '螺栓': ['螺栓', '螺柱'],
        '螺母': ['螺母'],
        '垫片': ['垫片', '密封垫'],
        '管道': ['管道', '钢管', '塑料管'],
        '泵': ['泵', '离心泵', '齿轮泵'],
        '电机': ['电机', '电动机'],
        '轴承': ['轴承'],
        '软管': ['软管'],
        '硅胶管': ['硅胶管'],
        '反应釜': ['反应釜'],
        '板': ['板', '铝板', '钢板'],
        '管': ['管'],
        '接头': ['接头'],
    }

    for core, keywords in fallback_map.items():
        for kw in keywords:
            if kw in name:
                return core

    return name