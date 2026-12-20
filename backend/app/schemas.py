from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["Adverse Event", "Product Quality", "Packaging", "Delivery", "Other"]
Level = Literal["Low", "Medium", "High"]
Status = Literal["Open", "Under Investigation", "Closed"]

CATEGORIES: tuple[str, ...] = Category.__args__
LEVELS: tuple[str, ...] = Level.__args__

EXTRACTED_FIELDS = (
    "customer_name", "product_name", "product_strength", "batch_number", "manufacturing_date",
    "expiry_date", "quantity_affected", "complaint_date", "complaint_description",
)


class ComplaintRequest(BaseModel):
    complaint_text: str = Field(min_length=10, max_length=20_000)


class Analysis(BaseModel):
    """What the workflow returns: extracted fields + risk assessment."""

    customer_name: str = ""
    product_name: str = ""
    product_strength: str = ""
    batch_number: str = ""
    manufacturing_date: str = ""
    expiry_date: str = ""
    quantity_affected: str = ""
    complaint_date: str = ""
    complaint_description: str = ""
    category: Category = "Other"
    severity: Level = "Low"
    priority: Level = "Low"
    adverse_event: bool = False
    rationale: str = ""
    red_flags: list[str] = []
    mode: Literal["llm", "rules"] = "rules"


class ComplaintCreate(BaseModel):
    customer_name: str = Field("", max_length=255)
    product_name: str = Field(..., min_length=1, max_length=255)
    product_strength: str = Field("", max_length=100)
    batch_number: str = Field("", max_length=100)
    manufacturing_date: str = Field("", max_length=100)
    expiry_date: str = Field("", max_length=100)
    quantity_affected: str = Field("", max_length=100)
    complaint_date: str = Field("", max_length=100)
    complaint_description: str = Field(..., min_length=1)
    category: Category
    severity: Level
    priority: Level
    adverse_event: bool = False
    rationale: str = ""


class SimilarRequest(BaseModel):
    product_name: str = Field("", max_length=255)
    batch_number: str = Field("", max_length=100)
    complaint_description: str = Field("", max_length=20_000)


class ComplaintUpdate(BaseModel):
    status: Status | None = None
    severity: Level | None = None
    priority: Level | None = None
    category: Category | None = None


class ComplaintOut(ComplaintCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: Status
    created_at: datetime | None = None
