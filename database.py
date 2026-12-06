from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./inquiry.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class InquiryRecord(Base):
    __tablename__ = "inquiry_records"

    id = Column(Integer, primary_key=True, index=True)
    part_name = Column(String(200), comment="物料名称")
    specification = Column(String(200), comment="规格型号")
    description = Column(Text, comment="描述")
    unit_price = Column(Float, comment="单价")
    factory = Column(String(200), comment="厂家")
    supplier = Column(String(200), comment="供应商")
    category = Column(String(100), comment="分类")
    created_at = Column(DateTime, default=datetime.now)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_sample_data():
    """初始化示例数据"""
    db = SessionLocal()
    if db.query(InquiryRecord).count() == 0:
        sample_data = [
            {"part_name": "不锈钢弯头", "specification": "DN50", "description": "304不锈钢90°弯头", "unit_price": 25.50, "factory": "宝钢", "supplier": "华东金属", "category": "管件"},
            {"part_name": "不锈钢弯头", "specification": "DN80", "description": "304不锈钢90°弯头", "unit_price": 42.80, "factory": "宝钢", "supplier": "华东金属", "category": "管件"},
            {"part_name": "不锈钢弯头", "specification": "DN100", "description": "316不锈钢90°弯头", "unit_price": 68.00, "factory": "太钢", "supplier": "华东金属", "category": "管件"},
            {"part_name": "螺栓", "specification": "M12x50", "description": "不锈钢六角螺栓", "unit_price": 1.20, "factory": "东台", "supplier": "标准件商城", "category": "紧固件"},
            {"part_name": "螺栓", "specification": "M16x60", "description": "碳钢镀锌六角螺栓", "unit_price": 0.85, "factory": "邯郸", "supplier": "标准件商城", "category": "紧固件"},
            {"part_name": "离心泵", "specification": "IS50-32-160", "description": "单级单吸离心泵", "unit_price": 3200.00, "factory": "上海凯泉", "supplier": "泵业集团", "category": "泵类"},
            {"part_name": "离心泵", "specification": "IS80-50-200", "description": "化工离心泵", "unit_price": 6800.00, "factory": "山东博泵", "supplier": "泵业集团", "category": "泵类"},
            {"part_name": "闸阀", "specification": "Z41H-16C DN50", "description": "铸钢闸阀", "unit_price": 185.00, "factory": "上海良工", "supplier": "阀门集团", "category": "阀门"},
            {"part_name": "闸阀", "specification": "Z41H-25C DN100", "description": "不锈钢闸阀", "unit_price": 680.00, "factory": "上海良工", "supplier": "阀门集团", "category": "阀门"},
            {"part_name": "管道", "specification": "DN50 SCH40", "description": "无缝钢管", "unit_price": 58.00, "factory": "宝钢", "supplier": "华东金属", "category": "管材"},
            {"part_name": "管道", "specification": "DN80 SCH40", "description": "无缝钢管", "unit_price": 98.00, "factory": "宝钢", "supplier": "华东金属", "category": "管材"},
            {"part_name": "轴承", "specification": "6205-2RS", "description": "深沟球轴承", "unit_price": 12.50, "factory": "哈尔滨轴承", "supplier": "轴承商城", "category": "轴承"},
            {"part_name": "轴承", "specification": "6308-2RS", "description": "深沟球轴承", "unit_price": 28.00, "factory": "哈尔滨轴承", "supplier": "轴承商城", "category": "轴承"},
            {"part_name": "电缆", "specification": "YJV 4x25", "description": "交联聚乙烯绝缘电力电缆", "unit_price": 128.00, "factory": "远东电缆", "supplier": "电缆集团", "category": "电缆"},
            {"part_name": "电缆", "specification": "BV 1x2.5", "description": "铜芯聚氯乙烯绝缘电线", "unit_price": 4.50, "factory": "远东电缆", "supplier": "电缆集团", "category": "电缆"},
        ]

        for data in sample_data:
            record = InquiryRecord(**data)
            db.add(record)
        db.commit()
        print(f"[INFO] 初始化了 {len(sample_data)} 条示例数据")
    db.close()
