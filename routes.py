from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from database import get_db, InquiryRecord, init_sample_data
from database import SessionLocal
import re

router = APIRouter()


class SearchRequest(BaseModel):
    query: str


class SearchResponse(BaseModel):
    results: List[dict] = []
    total: int = 0
    normalized_name: str = ""
    parsed_query: dict = {}


def init_database():
    """初始化数据库"""
    db = SessionLocal()
    if db.query(InquiryRecord).count() == 0:
        init_sample_data()
    db.close()


def parse_query(query: str) -> dict:
    """解析用户查询"""
    result = {
        "Name": query,
        "Specifications": [],
        "Materials": [],
        "Categories": []
    }

    # 提取规格（如 DN50, M12x50 等）
    spec_patterns = [
        r'DN\d+',
        r'M\d+x\d+',
        r'Z41H-\d+C',
        r'YJV\s*\S+',
        r'BV\s*\S+',
        r'IS\S+',
        r'\d+-\d+-\d+',
        r'SCH\d+',
        r'\d+x\d+',
    ]

    for pattern in spec_patterns:
        matches = re.findall(pattern, query, re.IGNORECASE)
        result["Specifications"].extend(matches)

    # 提取材料/类别关键词
    material_keywords = {
        "不锈钢": ["304", "316", "不锈钢"],
        "碳钢": ["碳钢", "镀锌"],
        "铸铁": ["铸铁"],
        "铜": ["铜"],
    }

    category_keywords = {
        "管件": ["弯头", "三通", "异径管", "管件"],
        "紧固件": ["螺栓", "螺母", "垫片", "紧固件"],
        "泵类": ["泵", "离心泵", "齿轮泵"],
        "阀门": ["闸阀", "球阀", "蝶阀", "截止阀", "阀门"],
        "管材": ["管道", "钢管", "管材"],
        "轴承": ["轴承"],
        "电缆": ["电缆", "电线"],
    }

    for keyword, terms in material_keywords.items():
        for term in terms:
            if term in query:
                result["Materials"].append(keyword)
                break

    for keyword, terms in category_keywords.items():
        for term in terms:
            if term in query:
                result["Categories"].append(keyword)
                break

    return result


def calculate_match_score(record: InquiryRecord, query: str, parsed: dict) -> float:
    """计算匹配分数"""
    score = 0.0
    query_lower = query.lower()

    # 基础关键词匹配
    searchable_text = f"{record.part_name} {record.specification} {record.description} {record.category}".lower()

    # 分词匹配
    query_words = re.split(r'[\s,，、;；]+', query)
    for word in query_words:
        if word.lower() in searchable_text:
            score += 0.3

    # 完整名称匹配
    if record.part_name and record.part_name.lower() in query_lower:
        score += 0.5

    # 规格匹配
    if parsed["Specifications"]:
        for spec in parsed["Specifications"]:
            if spec.lower() in (record.specification or "").lower():
                score += 0.4
            if spec.lower() in (record.description or "").lower():
                score += 0.2

    # 类别匹配
    if parsed["Categories"]:
        if record.category in parsed["Categories"]:
            score += 0.3

    # 材料匹配
    if parsed["Materials"]:
        for material in parsed["Materials"]:
            if material in (record.description or "") or material in (record.specification or ""):
                score += 0.2

    # 描述关键词匹配
    if record.description:
        desc_lower = record.description.lower()
        for word in query_words:
            if word.lower() in desc_lower:
                score += 0.1

    return min(score, 1.0)


@router.post("/search/intelligent", response_model=SearchResponse)
async def intelligent_search(request: SearchRequest, db: Session = Depends(get_db)):
    """智能搜索接口"""
    try:
        # 确保数据库已初始化
        init_database()

        query = request.query.strip()
        if not query:
            return SearchResponse(results=[], total=0, normalized_name="", parsed_query={})

        # 解析查询
        parsed = parse_query(query)
        normalized_name = parsed["Name"]

        # 获取所有记录
        records = db.query(InquiryRecord).all()

        # 计算匹配分数
        results = []
        for record in records:
            score = calculate_match_score(record, query, parsed)
            if score > 0:
                results.append({
                    "id": record.id,
                    "part_name": record.part_name,
                    "specification": record.specification,
                    "description": record.description,
                    "unit_price": record.unit_price,
                    "factory": record.factory,
                    "supplier": record.supplier,
                    "category": record.category,
                    "score": round(score, 3),
                })

        # 按分数排序
        results.sort(key=lambda x: x["score"], reverse=True)

        # 如果没有匹配结果，返回前20条作为推荐
        if not results:
            results = [{
                "id": r.id,
                "part_name": r.part_name,
                "specification": r.specification,
                "description": r.description,
                "unit_price": r.unit_price,
                "factory": r.factory,
                "supplier": r.supplier,
                "category": r.category,
                "score": 0.1,
            } for r in records[:20]]

        return SearchResponse(
            results=results[:50],
            total=len(results),
            normalized_name=normalized_name,
            parsed_query=parsed
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "ok", "service": "询价系统"}


@router.get("/records")
async def get_records(db: Session = Depends(get_db), category: Optional[str] = None, keyword: Optional[str] = None):
    """获取询价记录列表"""
    try:
        init_database()
        query = db.query(InquiryRecord)

        if category:
            query = query.filter(InquiryRecord.category == category)

        if keyword:
            keyword_like = f"%{keyword}%"
            query = query.filter(
                InquiryRecord.part_name.ilike(keyword_like) |
                InquiryRecord.specification.ilike(keyword_like) |
                InquiryRecord.description.ilike(keyword_like)
            )

        records = query.order_by(InquiryRecord.id.desc()).all()
        return {
            "total": len(records),
            "records": [{
                "id": r.id,
                "part_name": r.part_name,
                "specification": r.specification,
                "description": r.description,
                "unit_price": r.unit_price,
                "factory": r.factory,
                "supplier": r.supplier,
                "category": r.category,
            } for r in records]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取记录失败: {str(e)}")


@router.get("/categories")
async def get_categories(db: Session = Depends(get_db)):
    """获取所有分类"""
    try:
        init_database()
        categories = db.query(InquiryRecord.category).distinct().all()
        return {
            "categories": [c[0] for c in categories if c[0]]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取分类失败: {str(e)}")
