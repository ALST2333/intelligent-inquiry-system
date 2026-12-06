from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from database import get_db
from schemas import Supplier, SupplierCreate, SupplierUpdate, Part, PartCreate, PartUpdate, Inquiry, InquiryCreate, InquiryUpdate, Quotation, QuotationCreate, QuotationUpdate, SearchQuery, SearchResult, SearchResultItem
import crud
import vector_service
import csv_service
from typing import List

router = APIRouter()

def format_datetime(obj):
    """格式化datetime对象为ISO字符串"""
    if hasattr(obj, 'created_at') and obj.created_at:
        obj.created_at = obj.created_at.isoformat()
    if hasattr(obj, 'updated_at') and obj.updated_at:
        obj.updated_at = obj.updated_at.isoformat()
    if hasattr(obj, 'contract_date') and obj.contract_date:
        obj.contract_date = obj.contract_date.isoformat()
    return obj

def decode_content(content: bytes) -> str:
    """尝试多种编码解码文件内容"""
    encodings = ['utf-8', 'utf-8-sig', 'gbk', 'gb2312', 'latin-1']
    for encoding in encodings:
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("无法识别文件编码，请使用UTF-8或GBK编码保存CSV文件")

@router.get("/suppliers", response_model=list[Supplier])
def read_suppliers(db: Session = Depends(get_db)):
    """获取所有供应商列表"""
    suppliers = crud.get_suppliers(db)
    return [format_datetime(s) for s in suppliers]

@router.get("/suppliers/{supplier_id}", response_model=Supplier)
def read_supplier(supplier_id: int, db: Session = Depends(get_db)):
    """获取单个供应商详情"""
    db_supplier = crud.get_supplier(db, supplier_id)
    if db_supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return format_datetime(db_supplier)

@router.post("/suppliers", response_model=Supplier, status_code=201)
def create_supplier(supplier: SupplierCreate, db: Session = Depends(get_db)):
    """创建新供应商"""
    db_supplier = crud.create_supplier(db, supplier)
    return format_datetime(db_supplier)

@router.put("/suppliers/{supplier_id}", response_model=Supplier)
def update_supplier(supplier_id: int, supplier: SupplierUpdate, db: Session = Depends(get_db)):
    """更新供应商信息"""
    db_supplier = crud.update_supplier(db, supplier_id, supplier)
    if db_supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return format_datetime(db_supplier)

@router.delete("/suppliers/{supplier_id}", status_code=204)
def delete_supplier(supplier_id: int, db: Session = Depends(get_db)):
    """删除供应商"""
    success = crud.delete_supplier(db, supplier_id)
    if not success:
        raise HTTPException(status_code=404, detail="Supplier not found")

@router.get("/parts", response_model=list[Part])
def read_parts(db: Session = Depends(get_db)):
    """获取所有零件列表"""
    parts = crud.get_parts(db)
    return [format_datetime(p) for p in parts]

@router.get("/parts/{part_id}", response_model=Part)
def read_part(part_id: int, db: Session = Depends(get_db)):
    """获取单个零件详情"""
    db_part = crud.get_part(db, part_id)
    if db_part is None:
        raise HTTPException(status_code=404, detail="Part not found")
    return format_datetime(db_part)

@router.post("/parts", response_model=Part, status_code=201)
def create_part(part: PartCreate, db: Session = Depends(get_db)):
    """创建新零件"""
    db_part = crud.create_part(db, part)
    text = f"{db_part.part_name} {db_part.specification or ''} {db_part.description or ''} {db_part.code or ''}"
    vector_service.upsert_part_vector(db_part.id, text)
    return format_datetime(db_part)

@router.put("/parts/{part_id}", response_model=Part)
def update_part(part_id: int, part: PartUpdate, db: Session = Depends(get_db)):
    """更新零件信息"""
    db_part = crud.update_part(db, part_id, part)
    if db_part is None:
        raise HTTPException(status_code=404, detail="Part not found")
    text = f"{db_part.part_name} {db_part.specification or ''} {db_part.description or ''} {db_part.code or ''}"
    vector_service.upsert_part_vector(db_part.id, text)
    return format_datetime(db_part)

@router.delete("/parts/{part_id}", status_code=204)
def delete_part(part_id: int, db: Session = Depends(get_db)):
    """删除零件"""
    success = crud.delete_part(db, part_id)
    if not success:
        raise HTTPException(status_code=404, detail="Part not found")
    vector_service.delete_part_vector(part_id)

@router.get("/inquiries", response_model=list[Inquiry])
def read_inquiries(db: Session = Depends(get_db)):
    """获取所有询价单列表"""
    inquiries = crud.get_inquiries(db)
    result = []
    for inquiry in inquiries:
        inquiry = format_datetime(inquiry)
        if inquiry.part:
            inquiry.part_code = inquiry.part.part_code
            inquiry.part_name = inquiry.part.part_name
        result.append(inquiry)
    return result

@router.get("/inquiries/{inquiry_id}", response_model=Inquiry)
def read_inquiry(inquiry_id: int, db: Session = Depends(get_db)):
    """获取单个询价单详情"""
    db_inquiry = crud.get_inquiry(db, inquiry_id)
    if db_inquiry is None:
        raise HTTPException(status_code=404, detail="Inquiry not found")
    db_inquiry = format_datetime(db_inquiry)
    if db_inquiry.part:
        db_inquiry.part_code = db_inquiry.part.part_code
        db_inquiry.part_name = db_inquiry.part.part_name
    return db_inquiry

@router.post("/inquiries", response_model=Inquiry, status_code=201)
def create_inquiry(inquiry: InquiryCreate, db: Session = Depends(get_db)):
    """创建新询价单"""
    db_inquiry = crud.create_inquiry(db, inquiry)
    db_inquiry = format_datetime(db_inquiry)
    if db_inquiry.part:
        db_inquiry.part_code = db_inquiry.part.part_code
        db_inquiry.part_name = db_inquiry.part.part_name
    return db_inquiry

@router.put("/inquiries/{inquiry_id}", response_model=Inquiry)
def update_inquiry(inquiry_id: int, inquiry: InquiryUpdate, db: Session = Depends(get_db)):
    """更新询价单信息"""
    db_inquiry = crud.update_inquiry(db, inquiry_id, inquiry)
    if db_inquiry is None:
        raise HTTPException(status_code=404, detail="Inquiry not found")
    db_inquiry = format_datetime(db_inquiry)
    if db_inquiry.part:
        db_inquiry.part_code = db_inquiry.part.part_code
        db_inquiry.part_name = db_inquiry.part.part_name
    return db_inquiry

@router.delete("/inquiries/{inquiry_id}", status_code=204)
def delete_inquiry(inquiry_id: int, db: Session = Depends(get_db)):
    """删除询价单"""
    success = crud.delete_inquiry(db, inquiry_id)
    if not success:
        raise HTTPException(status_code=404, detail="Inquiry not found")

@router.get("/inquiries/status/{status}", response_model=list[Inquiry])
def read_inquiries_by_status(status: str, db: Session = Depends(get_db)):
    """按状态获取询价单列表"""
    inquiries = crud.get_inquiries_by_status(db, status)
    result = []
    for inquiry in inquiries:
        inquiry = format_datetime(inquiry)
        if inquiry.part:
            inquiry.part_code = inquiry.part.part_code
            inquiry.part_name = inquiry.part.part_name
        result.append(inquiry)
    return result

@router.get("/quotations", response_model=list[Quotation])
def read_quotations(db: Session = Depends(get_db)):
    """获取所有报价单列表"""
    quotations = crud.get_quotations(db)
    result = []
    for quotation in quotations:
        quotation = format_datetime(quotation)
        if quotation.inquiry:
            quotation.inquiry_code = quotation.inquiry.inquiry_code
        if quotation.supplier:
            quotation.supplier_code = quotation.supplier.supplier_code
            quotation.supplier_name = quotation.supplier.supplier_name
        result.append(quotation)
    return result

@router.get("/quotations/{quotation_id}", response_model=Quotation)
def read_quotation(quotation_id: int, db: Session = Depends(get_db)):
    """获取单个报价单详情"""
    db_quotation = crud.get_quotation(db, quotation_id)
    if db_quotation is None:
        raise HTTPException(status_code=404, detail="Quotation not found")
    db_quotation = format_datetime(db_quotation)
    if db_quotation.inquiry:
        db_quotation.inquiry_code = db_quotation.inquiry.inquiry_code
    if db_quotation.supplier:
        db_quotation.supplier_code = db_quotation.supplier.supplier_code
        db_quotation.supplier_name = db_quotation.supplier.supplier_name
    return db_quotation

@router.post("/quotations", response_model=Quotation, status_code=201)
def create_quotation(quotation: QuotationCreate, db: Session = Depends(get_db)):
    """创建新报价单"""
    db_quotation = crud.create_quotation(db, quotation)
    if db_quotation is None:
        raise HTTPException(status_code=404, detail="Inquiry not found")
    db_quotation = format_datetime(db_quotation)
    if db_quotation.inquiry:
        db_quotation.inquiry_code = db_quotation.inquiry.inquiry_code
    if db_quotation.supplier:
        db_quotation.supplier_code = db_quotation.supplier.supplier_code
        db_quotation.supplier_name = db_quotation.supplier.supplier_name
    return db_quotation

@router.put("/quotations/{quotation_id}", response_model=Quotation)
def update_quotation(quotation_id: int, quotation: QuotationUpdate, db: Session = Depends(get_db)):
    """更新报价单信息"""
    db_quotation = crud.update_quotation(db, quotation_id, quotation)
    if db_quotation is None:
        raise HTTPException(status_code=404, detail="Quotation not found")
    db_quotation = format_datetime(db_quotation)
    if db_quotation.inquiry:
        db_quotation.inquiry_code = db_quotation.inquiry.inquiry_code
    if db_quotation.supplier:
        db_quotation.supplier_code = db_quotation.supplier.supplier_code
        db_quotation.supplier_name = db_quotation.supplier.supplier_name
    return db_quotation

@router.delete("/quotations/{quotation_id}", status_code=204)
def delete_quotation(quotation_id: int, db: Session = Depends(get_db)):
    """删除报价单"""
    success = crud.delete_quotation(db, quotation_id)
    if not success:
        raise HTTPException(status_code=404, detail="Quotation not found")

@router.get("/quotations/inquiry/{inquiry_id}", response_model=list[Quotation])
def read_quotations_by_inquiry(inquiry_id: int, db: Session = Depends(get_db)):
    """按询价单获取报价单列表"""
    quotations = crud.get_quotations_by_inquiry(db, inquiry_id)
    result = []
    for quotation in quotations:
        quotation = format_datetime(quotation)
        if quotation.inquiry:
            quotation.inquiry_code = quotation.inquiry.inquiry_code
        if quotation.supplier:
            quotation.supplier_code = quotation.supplier.supplier_code
            quotation.supplier_name = quotation.supplier.supplier_name
        result.append(quotation)
    return result

@router.get("/quotations/supplier/{supplier_id}", response_model=list[Quotation])
def read_quotations_by_supplier(supplier_id: int, db: Session = Depends(get_db)):
    """按供应商获取报价单列表"""
    quotations = crud.get_quotations_by_supplier(db, supplier_id)
    result = []
    for quotation in quotations:
        quotation = format_datetime(quotation)
        if quotation.inquiry:
            quotation.inquiry_code = quotation.inquiry.inquiry_code
        if quotation.supplier:
            quotation.supplier_code = quotation.supplier.supplier_code
            quotation.supplier_name = quotation.supplier.supplier_name
        result.append(quotation)
    return result

@router.post("/search/intelligent", response_model=SearchResult)
def intelligent_search(search_query: SearchQuery, db: Session = Depends(get_db)):
    """
    智能搜索接口 - 完整的7步检索流程
    
    Step 1: 查询解析 (LLM) - 提取Name、Specification、Description
    Step 2: 名称标准化 (LLM) - 提取核心词
    Step 3: 初步检索 (Dense Search) - Top K=100
    Step 4: 混合排序 (Hybrid Fusion) - 分数融合
    Step 5: 交叉编码器精排 (Rerank) - Top K=20
    Step 6: 属性加权重排 (Attribute Rerank) - Top K=10
    Step 7: 结果输出 - 返回完整字段信息
    """
    all_parts = crud.get_parts(db)
    part_data_map = {}
    for part in all_parts:
        part_data_map[part.id] = {
            'part_name': part.part_name,
            'specification': part.specification or '',
            'description': part.description or ''
        }

    search_results, parsed_query, normalized_name = vector_service.search_parts(
        search_query.query, part_data_map, limit=10
    )

    final_results = []
    for r in search_results:
        db_part = crud.get_part(db, r['id'])
        if db_part:
            db_part = format_datetime(db_part)
            result_item = SearchResultItem(
                id=db_part.id,
                part_code=db_part.part_code,
                code=db_part.code,
                source=db_part.source,
                part_name=db_part.part_name,
                specification=db_part.specification,
                description=db_part.description,
                unit=db_part.unit,
                unit_text=db_part.unit_text,
                unit_price=db_part.unit_price,
                factory=db_part.factory,
                supplier=db_part.supplier,
                order_no=db_part.order_no,
                contract=db_part.contract,
                contract_date=db_part.contract_date,
                classification=db_part.classification,
                score=r.get('final_score', r.get('rerank_score', r.get('hybrid_score', r.get('score', 0))))
            )
            final_results.append(result_item)

    return SearchResult(
        results=final_results,
        parsed_query=parsed_query,
        normalized_name=normalized_name
    )

@router.post("/suppliers/import")
async def import_suppliers(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """批量导入供应商CSV文件"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="只支持CSV文件")

    try:
        content = await file.read()
        csv_content = decode_content(content)
        result = csv_service.import_suppliers_from_csv(db, csv_content)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导入失败: {str(e)}")

@router.post("/parts/import")
async def import_parts(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """批量导入零件文件（支持CSV和Excel格式）"""
    if not file.filename.lower().endswith(('.csv', '.xls', '.xlsx')):
        raise HTTPException(status_code=400, detail="只支持CSV、XLS、XLSX格式文件")

    try:
        content = await file.read()
        result = csv_service.import_parts_from_file(db, content, file.filename)

        all_parts = crud.get_parts(db)
        parts_to_index = []
        for part in all_parts:
            text = f"{part.part_name} {part.specification or ''} {part.description or ''} {part.code or ''}"
            parts_to_index.append((part.id, text))

        if parts_to_index:
            vector_service.batch_upsert_part_vectors(parts_to_index, batch_size=500)
            result['indexed_count'] = len(parts_to_index)

        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导入失败: {str(e)}")

@router.get("/suppliers/import/template", response_class=PlainTextResponse)
def get_supplier_csv_template():
    """获取供应商CSV导入模板"""
    return csv_service.generate_supplier_csv_template()

@router.get("/parts/import/template", response_class=PlainTextResponse)
def get_part_csv_template():
    """获取零件CSV导入模板"""
    return csv_service.generate_part_csv_template()