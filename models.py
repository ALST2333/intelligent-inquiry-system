from sqlalchemy import Column, Integer, String, Text, DECIMAL, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base
import datetime

class Supplier(Base):
    __tablename__ = "supplier"

    id = Column(Integer, primary_key=True, index=True)
    supplier_code = Column(String(50), unique=True, nullable=False)
    supplier_name = Column(String(100), nullable=False)
    contact_person = Column(String(200))
    phone = Column(String(20))
    email = Column(String(100))
    address = Column(Text)
    remark = Column(String(200))
    status = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.datetime.now)
    updated_at = Column(DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)

class Part(Base):
    __tablename__ = "part"

    id = Column(Integer, primary_key=True, index=True)
    part_code = Column(String(50), unique=True, nullable=False)
    code = Column(String(100))
    source = Column(String(50))
    part_name = Column(String(200), nullable=False)
    specification = Column(Text)
    description = Column(Text)
    unit = Column(String(50))
    unit_text = Column(String(50))
    unit_price = Column(DECIMAL(12, 2))
    factory = Column(String(100))
    supplier = Column(String(100))
    order_no = Column(String(50))
    contract = Column(String(50))
    contract_date = Column(DateTime)
    classification = Column(String(100))
    material = Column(String(50))
    created_at = Column(DateTime, default=datetime.datetime.now)
    updated_at = Column(DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)

class Inquiry(Base):
    __tablename__ = "inquiry"

    id = Column(Integer, primary_key=True, index=True)
    inquiry_code = Column(String(50), unique=True, nullable=False)
    part_id = Column(Integer, ForeignKey("part.id"))
    quantity = Column(Integer, nullable=False)
    requirement = Column(String(100))
    target_price = Column(DECIMAL(12, 2))
    status = Column(String(20), default="pending")
    created_at = Column(DateTime, default=datetime.datetime.now)
    updated_at = Column(DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)

    part = relationship("Part")

class Quotation(Base):
    __tablename__ = "quotation"

    id = Column(Integer, primary_key=True, index=True)
    quotation_code = Column(String(50), unique=True, nullable=False)
    inquiry_id = Column(Integer, ForeignKey("inquiry.id"))
    supplier_id = Column(Integer, ForeignKey("supplier.id"))
    unit_price = Column(DECIMAL(12, 2), nullable=False)
    total_price = Column(DECIMAL(12, 2), nullable=False)
    remark = Column(Text)
    status = Column(String(20), default="submitted")
    created_at = Column(DateTime, default=datetime.datetime.now)
    updated_at = Column(DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)

    inquiry = relationship("Inquiry")
    supplier = relationship("Supplier")