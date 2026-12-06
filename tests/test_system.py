import os
import sys
import time
import requests
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BASE_URL = "http://localhost:8081/api"

def test_parts_api():
    print("=" * 60)
    print("测试1: 获取零件列表")
    print("=" * 60)
    try:
        response = requests.get(f"{BASE_URL}/parts")
        print(f"状态码: {response.status_code}")
        parts = response.json()
        print(f"零件数量: {len(parts)}")
        if parts:
            print("前3条零件:")
            for p in parts[:3]:
                print(f"  - {p['part_name']} ({p['specification']})")
    except Exception as e:
        print(f"失败: {e}")

def test_search_api():
    print("\n" + "=" * 60)
    print("测试2: 智能搜索")
    print("=" * 60)
    
    test_queries = [
        "不锈钢弯头 DN50",
        "法兰闸阀 PN25",
        "螺栓",
        "离心泵",
        "碳钢材质的管道配件"
    ]
    
    for query in test_queries:
        print(f"\n查询: '{query}'")
        try:
            start_time = time.time()
            response = requests.post(f"{BASE_URL}/search/intelligent", json={"query": query})
            elapsed = time.time() - start_time
            
            if response.status_code == 200:
                result = response.json()
                print(f"耗时: {elapsed:.2f}s")
                print(f"解析结果: Name={result['normalized_name']}")
                print(f"命中结果: {len(result['results'])}条")
                for i, item in enumerate(result['results'][:5]):
                    print(f"  {i+1}. {item['part_name']} - {item['specification']} (匹配度: {item['score']:.4f})")
            else:
                print(f"失败: {response.status_code}")
        except Exception as e:
            print(f"失败: {e}")

def test_csv_import():
    print("\n" + "=" * 60)
    print("测试3: CSV导入")
    print("=" * 60)
    
    csv_content = """Code;Source;Name;Specification;Description;Unit;UnitText;UnitPrice;Factory;Supplier;OrderNo;Contract;ContractDate;Classification
P001;ERP;螺栓M10;M10x50;碳钢材质;个;个;1.5;XX工厂;XX供应商;ORD001;CON001;2024-01-01;紧固件
P002;ERP;法兰闸阀;PN25 DN20;不锈钢材质;个;个;250.00;XX阀门厂;XX供应商;ORD002;CON002;2024-02-15;阀门
P003;ERP;不锈钢弯头;DN50;304不锈钢;个;个;85.00;XX管件厂;XX供应商;ORD003;CON003;2024-03-20;管件
P004;ERP;离心泵;Q=10m3/h;铸铁材质;台;台;3500.00;XX泵业;XX供应商;ORD004;CON004;2024-04-10;泵类
P005;ERP;电机;Y2-100L-4;铜线绕组;台;台;1200.00;XX电机厂;XX供应商;ORD005;CON005;2024-05-05;电机
P006;ERP;碳钢法兰;DN100 PN16;碳钢材质;个;个;120.00;XX管件厂;XX供应商;ORD006;CON006;2024-06-10;管件
P007;ERP;橡胶密封垫;DN80;丁腈橡胶;个;个;5.00;XX密封件厂;XX供应商;ORD007;CON007;2024-07-15;密封件
P008;ERP;轴承座;UCP205;铸铁材质;个;个;80.00;XX轴承厂;XX供应商;ORD008;CON008;2024-08-20;轴承
P009;ERP;截止阀;DN32 PN40;铸钢材质;个;个;180.00;XX阀门厂;XX供应商;ORD009;CON009;2024-09-25;阀门
P010;ERP;三通接头;DN25;黄铜材质;个;个;25.00;XX管件厂;XX供应商;ORD010;CON010;2024-10-30;管件
"""
    
    try:
        start_time = time.time()
        response = requests.post(f"{BASE_URL}/parts/import", files={"file": ("test_parts.csv", csv_content, "text/csv")})
        elapsed = time.time() - start_time
        
        print(f"耗时: {elapsed:.2f}s")
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"导入结果:")
            print(f"  成功: {result.get('success_count', 0)}条")
            print(f"  失败: {result.get('error_count', 0)}条")
            print(f"  已索引: {result.get('indexed_count', 0)}条")
            if result.get('errors'):
                print(f"  错误: {result['errors']}")
    except Exception as e:
        print(f"失败: {e}")

if __name__ == "__main__":
    print("\n智能询价系统 - 功能测试")
    print("=" * 60)
    
    test_csv_import()
    test_parts_api()
    test_search_api()
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)