from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text

from app.database import Base


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)

    customer_name = Column(String(255))
    product_name = Column(String(255), index=True)
    product_strength = Column(String(100))
    batch_number = Column(String(100), index=True)

    manufacturing_date = Column(String(100))
    expiry_date = Column(String(100))
    quantity_affected = Column(String(100))
    complaint_date = Column(String(100))

    complaint_description = Column(Text)

    category = Column(String(100), index=True)
    severity = Column(String(50), index=True)
    priority = Column(String(50))
    adverse_event = Column(Boolean, default=False)
    rationale = Column(Text, default="")

    status = Column(String(30), default="Open", index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
