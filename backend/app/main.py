from fastapi import UploadFile, File
from pypdf import PdfReader
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.database import Base, engine
from app import models
from app.workflow import complaint_workflow
from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Complaint

app = FastAPI(title="AIVOA Complaint Management System")
Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
class ComplaintRequest(BaseModel):
    complaint_text: str
class SaveComplaintRequest(BaseModel):
    customer_name: str = ""
    product_name: str = ""
    product_strength: str = ""
    batch_number: str = ""
    manufacturing_date: str = ""
    expiry_date: str = ""
    quantity_affected: str = ""
    complaint_date: str = ""
    complaint_description: str = ""
    category: str = ""
    severity: str = ""
    priority: str = ""

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()

@app.get("/")
def home():
    return {
        "message": "AIVOA Complaint Management System API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.post("/analyze-complaint")
def analyze_complaint(request: ComplaintRequest):

    result = complaint_workflow.invoke({
        "complaint_text": request.complaint_text
    })

    print("LANGGRAPH RESULT:")
    print(result)

    return result["final_data"]
@app.post("/analyze-pdf")
async def analyze_pdf(file: UploadFile = File(...)):

    reader = PdfReader(file.file)

    text = ""

    for page in reader.pages:
        page_text = page.extract_text()

        if page_text:
            text += page_text + "\n"

    if not text.strip():
        return {
            "error": "Could not extract text from PDF"
        }

    result = complaint_workflow.invoke({
        "complaint_text": text
    })

    return result["final_data"]
@app.post("/complaints")
def save_complaint(
    complaint: SaveComplaintRequest,
    db: Session = Depends(get_db)
):
    new_complaint = Complaint(
        customer_name=complaint.customer_name,
        product_name=complaint.product_name,
        product_strength=complaint.product_strength,
        batch_number=complaint.batch_number,
        manufacturing_date=complaint.manufacturing_date,
        expiry_date=complaint.expiry_date,
        quantity_affected=complaint.quantity_affected,
        complaint_date=complaint.complaint_date,
        complaint_description=complaint.complaint_description,
        category=complaint.category,
        severity=complaint.severity,
        priority=complaint.priority
    )

    db.add(new_complaint)
    db.commit()
    db.refresh(new_complaint)

    return {
        "message": "Complaint saved successfully",
        "complaint_id": new_complaint.id
    }