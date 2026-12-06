import csv
import time
from io import StringIO
from sqlalchemy.orm import Session
from models import Supplier, Part
from decimal import Decimal, InvalidOperation
import datetime
import crud
import os

BATCH_SIZE = int(os.getenv("BATCH_SIZE", "500"))

def parse_datetime(date_str):
    """
    解析日期时间字符串，支持多种格式
    
    Args:
        date_str: 日期时间字符串
        
    Returns:
        解析后的datetime对象，解析失败返回None
    """
    if not date_str:
        return None
    date_str = date_str.strip()
    if date_str.upper() == 'NULL':
        return None
    formats = ['%Y-%m-%d', '%Y/%m/%d', '%Y.%m.%d', '%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%d %H:%M:%S']
    for fmt in formats:
        try:
            return datetime.datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None

def parse_decimal(value_str):
    """
    解析十进制数字字符串
    
    Args:
        value_str: 数字字符串
        
    Returns:
        解析后的Decimal对象，解析失败返回None
    """
    if not value_str:
        return None
    value_str = value_str.strip()
    if value_str.upper() == 'NULL':
        return None
    try:
        return Decimal(value_str)
    except InvalidOperation:
        return None

def detect_delimiter(csv_content: str) -> str:
    """
    自动检测CSV分隔符
    
    Args:
        csv_content: CSV内容
        
    Returns:
        检测到的分隔符
    """
    sniffer = csv.Sniffer()
    try:
        dialect = sniffer.sniff(csv_content)
        return dialect.delimiter
    except:
        if ';' in csv_content:
            return ';'
        return ','

def read_excel_file(file_content: bytes) -> list[dict]:
    """
    读取Excel文件(.xls/.xlsx)内容
    
    Args:
        file_content: Excel文件二进制内容
        
    Returns:
        数据行列表（每行是一个字典）
    """
    try:
        import openpyxl
        from io import BytesIO
        
        wb = openpyxl.load_workbook(BytesIO(file_content), data_only=True)
        ws = wb.active
        
        headers = []
        for cell in ws[1]:
            headers.append(str(cell.value).strip() if cell.value else '')
        
        rows = []
        for row in ws.iter_rows(min_row=2):
            row_data = {}
            for i, cell in enumerate(row):
                if i < len(headers):
                    value = cell.value
                    if isinstance(value, datetime.datetime):
                        value = value.strftime('%Y-%m-%d')
                    elif isinstance(value, (int, float)):
                        value = str(value)
                    row_data[headers[i]] = value if value else ''
            if any(row_data.values()):
                rows.append(row_data)
        
        print(f"[INFO] 成功读取Excel文件，共{len(rows)}条数据")
        return rows
        
    except ImportError:
        print("[WARN] openpyxl未安装，尝试使用xlrd")
        try:
            import xlrd
            from io import BytesIO
            
            wb = xlrd.open_workbook(file_contents=file_content)
            ws = wb.sheet_by_index(0)
            
            headers = []
            for cell in ws.row(0):
                headers.append(str(cell.value).strip() if cell.value else '')
            
            rows = []
            for row_idx in range(1, ws.nrows):
                row_data = {}
                for col_idx in range(ws.ncols):
                    if col_idx < len(headers):
                        value = ws.cell_value(row_idx, col_idx)
                        if isinstance(value, float) and value == int(value):
                            value = str(int(value))
                        elif isinstance(value, str):
                            value = value.strip()
                        elif isinstance(value, datetime.datetime):
                            value = value.strftime('%Y-%m-%d')
                        row_data[headers[col_idx]] = value if value else ''
                if any(row_data.values()):
                    rows.append(row_data)
            
            print(f"[INFO] 成功读取Excel文件(xls)，共{len(rows)}条数据")
            return rows
            
        except Exception as e:
            print(f"[ERROR] Excel读取失败: {e}")
            raise ValueError(f"Excel文件读取失败: {str(e)}")

def read_csv_file(file_content: bytes, filename: str) -> list[dict]:
    """
    读取CSV文件内容，支持多种编码
    
    Args:
        file_content: CSV文件二进制内容
        filename: 文件名
        
    Returns:
        数据行列表（每行是一个字典）
    """
    encodings = ['utf-8', 'utf-8-sig', 'gbk', 'gb2312', 'latin-1']
    csv_content = None
    
    for encoding in encodings:
        try:
            csv_content = file_content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    
    if csv_content is None:
        raise ValueError("无法识别文件编码，请使用UTF-8或GBK编码保存文件")
    
    delimiter = detect_delimiter(csv_content)
    reader = csv.DictReader(StringIO(csv_content), delimiter=delimiter)
    
    rows = []
    for row in reader:
        cleaned_row = {}
        for key, value in row.items():
            cleaned_row[key.strip()] = value.strip() if value else ''
        rows.append(cleaned_row)
    
    print(f"[INFO] 成功读取CSV文件，共{len(rows)}条数据")
    return rows

def parse_file(file_content: bytes, filename: str) -> list[dict]:
    """
    根据文件类型自动解析文件内容
    
    Args:
        file_content: 文件二进制内容
        filename: 文件名
        
    Returns:
        数据行列表（每行是一个字典）
    """
    if filename.lower().endswith(('.xls', '.xlsx')):
        return read_excel_file(file_content)
    elif filename.lower().endswith('.csv'):
        return read_csv_file(file_content, filename)
    else:
        raise ValueError(f"不支持的文件格式: {filename}")

def import_suppliers_from_csv(db: Session, csv_content: str) -> dict:
    """
    从CSV文件批量导入供应商数据
    
    Args:
        db: 数据库会话
        csv_content: CSV内容
        
    Returns:
        导入结果统计
    """
    success_count = 0
    error_count = 0
    errors = []
    batch_data = []
    
    try:
        delimiter = detect_delimiter(csv_content)
        reader = csv.DictReader(StringIO(csv_content), delimiter=delimiter)
        
        start_time = time.time()
        
        for row_num, row in enumerate(reader, start=2):
            try:
                supplier_data = {
                    'supplier_code': crud.generate_code("SUP"),
                    'supplier_name': row.get('supplier_name', '').strip(),
                    'contact_person': row.get('contact_person', '').strip() or None,
                    'phone': row.get('phone', '').strip() or None,
                    'email': row.get('email', '').strip() or None,
                    'address': row.get('address', '').strip() or None,
                    'remark': row.get('remark', '').strip() or None,
                    'status': int(row.get('status', '1')) if row.get('status', '').strip() else 1,
                    'created_at': datetime.datetime.now(),
                    'updated_at': datetime.datetime.now()
                }
                
                if not supplier_data['supplier_name']:
                    errors.append(f"第{row_num}行: 供应商名称不能为空")
                    error_count += 1
                    continue
                
                batch_data.append(supplier_data)
                
                if len(batch_data) >= BATCH_SIZE:
                    db.bulk_insert_mappings(Supplier, batch_data)
                    db.commit()
                    success_count += len(batch_data)
                    print(f"[INFO] 批量插入供应商 {success_count} 条")
                    batch_data = []
            
            except Exception as e:
                db.rollback()
                errors.append(f"第{row_num}行: {str(e)}")
                error_count += 1
        
        if batch_data:
            db.bulk_insert_mappings(Supplier, batch_data)
            db.commit()
            success_count += len(batch_data)
        
        elapsed = time.time() - start_time
        print(f"[INFO] 供应商导入完成，共 {success_count} 条，耗时 {elapsed:.2f}s")
    
    except Exception as e:
        db.rollback()
        return {'success': False, 'message': f'CSV解析错误: {str(e)}'}
    
    return {
        'success': True,
        'success_count': success_count,
        'error_count': error_count,
        'errors': errors[:10]
    }

def import_parts_from_file(db: Session, file_content: bytes, filename: str) -> dict:
    """
    从文件(Excel/CSV)批量导入零件数据
    
    Args:
        db: 数据库会话
        file_content: 文件二进制内容
        filename: 文件名
        
    Returns:
        导入结果统计
    """
    success_count = 0
    error_count = 0
    errors = []
    batch_data = []
    
    try:
        rows = parse_file(file_content, filename)
        
        start_time = time.time()
        
        for row_num, row in enumerate(rows, start=2):
            try:
                part_data = {
                    'part_code': crud.generate_code("PRT"),
                    'code': row.get('Code', '').strip() or None,
                    'source': row.get('Source', '').strip() or None,
                    'part_name': row.get('Name', '').strip() or row.get('part_name', '').strip(),
                    'specification': row.get('Specification', '').strip() or row.get('specification', '').strip() or None,
                    'description': row.get('Description', '').strip() or row.get('description', '').strip() or None,
                    'unit': row.get('Unit', '').strip() or row.get('unit', '').strip() or None,
                    'unit_text': row.get('UnitText', '').strip() or None,
                    'unit_price': parse_decimal(row.get('UnitPrice', '')),
                    'factory': row.get('Factory', '').strip() or None,
                    'supplier': row.get('Supplier', '').strip() or None,
                    'order_no': row.get('OrderNo', '').strip() or None,
                    'contract': row.get('Contract', '').strip() or None,
                    'contract_date': parse_datetime(row.get('ContractDate', '')),
                    'classification': row.get('Classification', '').strip() or None,
                    'material': row.get('material', '').strip() or None,
                    'created_at': datetime.datetime.now(),
                    'updated_at': datetime.datetime.now()
                }
                
                if not part_data['part_name']:
                    errors.append(f"第{row_num}行: 物料名称不能为空")
                    error_count += 1
                    continue
                
                batch_data.append(part_data)
                
                if len(batch_data) >= BATCH_SIZE:
                    db.bulk_insert_mappings(Part, batch_data)
                    db.commit()
                    success_count += len(batch_data)
                    print(f"[INFO] 批量插入零件 {success_count} 条")
                    batch_data = []
            
            except Exception as e:
                db.rollback()
                errors.append(f"第{row_num}行: {str(e)}")
                error_count += 1
        
        if batch_data:
            db.bulk_insert_mappings(Part, batch_data)
            db.commit()
            success_count += len(batch_data)
        
        elapsed = time.time() - start_time
        print(f"[INFO] 零件导入完成，共 {success_count} 条，耗时 {elapsed:.2f}s")
    
    except ValueError as e:
        return {'success': False, 'message': str(e)}
    except Exception as e:
        db.rollback()
        return {'success': False, 'message': f'文件解析错误: {str(e)}'}
    
    return {
        'success': True,
        'success_count': success_count,
        'error_count': error_count,
        'errors': errors[:10]
    }

def import_parts_from_csv(db: Session, csv_content: str) -> dict:
    """
    从CSV字符串批量导入零件数据（兼容旧接口）
    
    Args:
        db: 数据库会话
        csv_content: CSV内容字符串
        
    Returns:
        导入结果统计
    """
    return import_parts_from_file(db, csv_content.encode('utf-8'), 'data.csv')

def generate_supplier_csv_template() -> str:
    """
    生成供应商CSV导入模板
    
    Returns:
        CSV格式的模板内容
    """
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['supplier_name', 'contact_person', 'phone', 'email', 'address', 'remark', 'status'])
    writer.writerow(['示例供应商', '张三', '13800138000', 'zhangsan@example.com', '北京市朝阳区', '测试供应商', '1'])
    return output.getvalue()

def generate_part_csv_template() -> str:
    """
    生成零件CSV导入模板
    
    Returns:
        CSV格式的模板内容
    """
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['Code', 'Source', 'Name', 'Specification', 'Description', 'Unit', 'UnitText', 'UnitPrice', 'Factory', 'Supplier', 'OrderNo', 'Contract', 'ContractDate', 'Classification'])
    writer.writerow(['P001', 'ERP', '螺栓M10', 'M10x50', '碳钢材质', '个', '个', '1.5', 'XX工厂', 'XX供应商', 'ORD001', 'CON001', '2024-01-01', '紧固件'])
    return output.getvalue()