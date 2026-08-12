from sqlalchemy import Column, Integer, String, Text

from app.database import Base


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)

    customer_name = Column(String(255))
    product_name = Column(String(255))
    product_strength = Column(String(100))
    batch_number = Column(String(100))

    manufacturing_date = Column(String(100))
    expiry_date = Column(String(100))
    quantity_affected = Column(String(100))
    complaint_date = Column(String(100))

    complaint_description = Column(Text)

    category = Column(String(100))
    severity = Column(String(50))
    priority = Column(String(50))