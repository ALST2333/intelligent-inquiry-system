from pydantic import BaseModel
from decimal import Decimal
from typing import Optional
from datetime import datetime

class SupplierBase(BaseModel):
    supplier_name: str
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    remark: Optional[str] = None
    status: Optional[int] = 1

class SupplierCreate(SupplierBase):
    pass

class SupplierUpdate(SupplierBase):
    supplier_code: Optional[str] = None

class Supplier(SupplierBase):
    id: int
    supplier_code: str
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

class PartBase(BaseModel):
    part_name: str
    code: Optional[str] = None
    source: Optional[str] = None
    specification: Optional[str] = None
    description: Optional[str] = None
    unit: Optional[str] = None
    unit_text: Optional[str] = None
    unit_price: Optional[Decimal] = None
    factory: Optional[str] = None
    supplier: Optional[str] = None
    order_no: Optional[str] = None
    contract: Optional[str] = None
    contract_date: Optional[datetime] = None
    classification: Optional[str] = None
    material: Optional[str] = None

class PartCreate(PartBase):
    pass

class PartUpdate(PartBase):
    part_code: Optional[str] = None

class Part(PartBase):
    id: int
    part_code: str
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

class InquiryBase(BaseModel):
    part_id: int
    quantity: int
    requirement: Optional[str] = None
    target_price: Optional[Decimal] = None
    status: Optional[str] = "pending"

class InquiryCreate(InquiryBase):
    pass

class InquiryUpdate(InquiryBase):
    inquiry_code: Optional[str] = None

class Inquiry(InquiryBase):
    id: int
    inquiry_code: str
    part_code: Optional[str] = None
    part_name: Optional[str] = None
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

class QuotationBase(BaseModel):
    inquiry_id: int
    supplier_id: int
    unit_price: Decimal
    remark: Optional[str] = None
    status: Optional[str] = "submitted"

class QuotationCreate(QuotationBase):
    pass

class QuotationUpdate(QuotationBase):
    quotation_code: Optional[str] = None

class Quotation(QuotationBase):
    id: int
    quotation_code: str
    inquiry_code: Optional[str] = None
    supplier_code: Optional[str] = None
    supplier_name: Optional[str] = None
    total_price: Decimal
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

class SearchQuery(BaseModel):
    query: str

class SearchResultItem(BaseModel):
    id: int
    part_code: str
    code: Optional[str]
    source: Optional[str]
    part_name: str
    specification: Optional[str]
    description: Optional[str]
    unit: Optional[str]
    unit_text: Optional[str]
    unit_price: Optional[Decimal]
    factory: Optional[str]
    supplier: Optional[str]
    order_no: Optional[str]
    contract: Optional[str]
    contract_date: Optional[str]
    classification: Optional[str]
    score: float

    class Config:
        from_attributes = True

class SearchResult(BaseModel):
    results: list[SearchResultItem]
    parsed_query: dict
    normalized_name: str