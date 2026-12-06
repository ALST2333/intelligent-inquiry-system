from sqlalchemy.orm import Session
from models import Supplier, Part, Inquiry, Quotation
from schemas import SupplierCreate, SupplierUpdate, PartCreate, PartUpdate, InquiryCreate, InquiryUpdate, QuotationCreate, QuotationUpdate
from decimal import Decimal

def generate_code(prefix: str) -> str:
    import time
    import random
    return f"{prefix}{int(time.time())}{random.randint(100, 999)}"

def get_supplier(db: Session, supplier_id: int):
    return db.query(Supplier).filter(Supplier.id == supplier_id).first()

def get_supplier_by_code(db: Session, code: str):
    return db.query(Supplier).filter(Supplier.supplier_code == code).first()

def get_suppliers(db: Session):
    return db.query(Supplier).all()

def create_supplier(db: Session, supplier: SupplierCreate):
    db_supplier = Supplier(
        supplier_code=generate_code("SUP"),
        supplier_name=supplier.supplier_name,
        contact_person=supplier.contact_person,
        phone=supplier.phone,
        email=supplier.email,
        address=supplier.address,
        remark=supplier.remark,
        status=supplier.status
    )
    db.add(db_supplier)
    db.commit()
    db.refresh(db_supplier)
    return db_supplier

def update_supplier(db: Session, supplier_id: int, supplier: SupplierUpdate):
    db_supplier = get_supplier(db, supplier_id)
    if not db_supplier:
        return None
    update_data = supplier.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_supplier, key, value)
    db.commit()
    db.refresh(db_supplier)
    return db_supplier

def delete_supplier(db: Session, supplier_id: int):
    db_supplier = get_supplier(db, supplier_id)
    if not db_supplier:
        return False
    db.delete(db_supplier)
    db.commit()
    return True

def get_part(db: Session, part_id: int):
    return db.query(Part).filter(Part.id == part_id).first()

def get_part_by_code(db: Session, code: str):
    return db.query(Part).filter(Part.part_code == code).first()

def get_parts(db: Session):
    return db.query(Part).all()

def create_part(db: Session, part: PartCreate):
    db_part = Part(
        part_code=generate_code("PRT"),
        code=part.code,
        source=part.source,
        part_name=part.part_name,
        specification=part.specification,
        description=part.description,
        unit=part.unit,
        unit_text=part.unit_text,
        unit_price=part.unit_price,
        factory=part.factory,
        supplier=part.supplier,
        order_no=part.order_no,
        contract=part.contract,
        contract_date=part.contract_date,
        classification=part.classification,
        material=part.material
    )
    db.add(db_part)
    db.commit()
    db.refresh(db_part)
    return db_part

def update_part(db: Session, part_id: int, part: PartUpdate):
    db_part = get_part(db, part_id)
    if not db_part:
        return None
    update_data = part.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_part, key, value)
    db.commit()
    db.refresh(db_part)
    return db_part

def delete_part(db: Session, part_id: int):
    db_part = get_part(db, part_id)
    if not db_part:
        return False
    db.delete(db_part)
    db.commit()
    return True

def get_inquiry(db: Session, inquiry_id: int):
    return db.query(Inquiry).filter(Inquiry.id == inquiry_id).first()

def get_inquiry_by_code(db: Session, code: str):
    return db.query(Inquiry).filter(Inquiry.inquiry_code == code).first()

def get_inquiries(db: Session):
    return db.query(Inquiry).all()

def get_inquiries_by_status(db: Session, status: str):
    return db.query(Inquiry).filter(Inquiry.status == status).all()

def create_inquiry(db: Session, inquiry: InquiryCreate):
    db_inquiry = Inquiry(
        inquiry_code=generate_code("INQ"),
        part_id=inquiry.part_id,
        quantity=inquiry.quantity,
        requirement=inquiry.requirement,
        target_price=inquiry.target_price,
        status=inquiry.status
    )
    db.add(db_inquiry)
    db.commit()
    db.refresh(db_inquiry)
    return db_inquiry

def update_inquiry(db: Session, inquiry_id: int, inquiry: InquiryUpdate):
    db_inquiry = get_inquiry(db, inquiry_id)
    if not db_inquiry:
        return None
    update_data = inquiry.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_inquiry, key, value)
    db.commit()
    db.refresh(db_inquiry)
    return db_inquiry

def delete_inquiry(db: Session, inquiry_id: int):
    db_inquiry = get_inquiry(db, inquiry_id)
    if not db_inquiry:
        return False
    db.delete(db_inquiry)
    db.commit()
    return True

def get_quotation(db: Session, quotation_id: int):
    return db.query(Quotation).filter(Quotation.id == quotation_id).first()

def get_quotation_by_code(db: Session, code: str):
    return db.query(Quotation).filter(Quotation.quotation_code == code).first()

def get_quotations(db: Session):
    return db.query(Quotation).all()

def get_quotations_by_inquiry(db: Session, inquiry_id: int):
    return db.query(Quotation).filter(Quotation.inquiry_id == inquiry_id).all()

def get_quotations_by_supplier(db: Session, supplier_id: int):
    return db.query(Quotation).filter(Quotation.supplier_id == supplier_id).all()

def create_quotation(db: Session, quotation: QuotationCreate):
    db_inquiry = get_inquiry(db, quotation.inquiry_id)
    if not db_inquiry:
        return None
    
    total_price = quotation.unit_price * Decimal(db_inquiry.quantity)
    
    db_quotation = Quotation(
        quotation_code=generate_code("QUO"),
        inquiry_id=quotation.inquiry_id,
        supplier_id=quotation.supplier_id,
        unit_price=quotation.unit_price,
        total_price=total_price,
        remark=quotation.remark,
        status=quotation.status
    )
    db.add(db_quotation)
    db.commit()
    db.refresh(db_quotation)
    return db_quotation

def update_quotation(db: Session, quotation_id: int, quotation: QuotationUpdate):
    db_quotation = get_quotation(db, quotation_id)
    if not db_quotation:
        return None
    
    update_data = quotation.dict(exclude_unset=True)
    
    if "unit_price" in update_data:
        db_inquiry = get_inquiry(db, db_quotation.inquiry_id)
        if db_inquiry:
            update_data["total_price"] = update_data["unit_price"] * Decimal(db_inquiry.quantity)
    
    for key, value in update_data.items():
        setattr(db_quotation, key, value)
    
    db.commit()
    db.refresh(db_quotation)
    return db_quotation

def delete_quotation(db: Session, quotation_id: int):
    db_quotation = get_quotation(db, quotation_id)
    if not db_quotation:
        return False
    db.delete(db_quotation)
    db.commit()
    return True
