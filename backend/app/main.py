import csv
import io
from collections import Counter
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from sqlalchemy.orm import Session

from app import config
from app.database import Base, engine, get_db
from app.duplicates import find_similar
from app.models import Complaint
from app.schemas import (
    Analysis,
    ComplaintCreate,
    ComplaintOut,
    ComplaintRequest,
    ComplaintUpdate,
    SimilarRequest,
)
from app.workflow import analyze


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="AIVOA Complaint Management System",
    description="AI-assisted intake, risk assessment and tracking of pharmaceutical product complaints.",
    version="2.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "AIVOA Complaint Management System API is running", "docs": "/docs"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "mode": "llm" if config.GROQ_API_KEY else "rules"}


@app.post("/analyze-complaint", response_model=Analysis)
def analyze_complaint(request: ComplaintRequest):
    return analyze(request.complaint_text)


@app.post("/analyze-pdf", response_model=Analysis)
async def analyze_pdf(file: UploadFile = File(...)):
    data = await file.read()
    if len(data) > config.MAX_PDF_BYTES:
        raise HTTPException(413, "PDF is larger than 5 MB.")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "Please upload a PDF file.")
    try:
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except PdfReadError as e:
        raise HTTPException(400, "The PDF could not be read.") from e
    if len(text.strip()) < 10:
        raise HTTPException(422, "No text found in the PDF (scanned PDFs need OCR first).")
    return analyze(text[: config.MAX_COMPLAINT_CHARS])


@app.post("/complaints", status_code=201)
def save_complaint(complaint: ComplaintCreate, db: Session = Depends(get_db)):
    record = Complaint(**complaint.model_dump())
    duplicates = find_similar(db, record.product_name, record.batch_number, record.complaint_description)
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"message": "Complaint saved successfully", "complaint_id": record.id,
            "possible_duplicates": duplicates}


@app.post("/complaints/similar")
def similar_complaints(request: SimilarRequest, db: Session = Depends(get_db)):
    """Earlier complaints on the same batch or with similar wording (call before saving)."""
    return find_similar(db, request.product_name, request.batch_number, request.complaint_description)


def _filtered(db: Session, severity, category, status, q):
    query = db.query(Complaint)
    if severity:
        query = query.filter(Complaint.severity == severity)
    if category:
        query = query.filter(Complaint.category == category)
    if status:
        query = query.filter(Complaint.status == status)
    if q:
        like = f"%{q}%"
        query = query.filter(
            Complaint.product_name.ilike(like) | Complaint.batch_number.ilike(like)
            | Complaint.customer_name.ilike(like)
        )
    return query.order_by(Complaint.id.desc())


@app.get("/complaints", response_model=list[ComplaintOut])
def list_complaints(
    severity: str | None = None,
    category: str | None = None,
    status: str | None = None,
    q: str | None = Query(None, description="Search product, batch or customer"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return _filtered(db, severity, category, status, q).limit(limit).all()


EXPORT_COLUMNS = ["id", "created_at", "status", "category", "severity", "priority", "adverse_event",
                  "customer_name", "product_name", "product_strength", "batch_number", "manufacturing_date",
                  "expiry_date", "quantity_affected", "complaint_date", "complaint_description", "rationale"]


def _cell(value) -> str:
    text = "" if value is None else str(value)
    # stop spreadsheet formula injection from complaint text ("=HYPERLINK(...)")
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@app.get("/complaints/export.csv")
def export_complaints(
    severity: str | None = None,
    category: str | None = None,
    status: str | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
):
    """The register (with the same filters as GET /complaints) as a CSV for Excel or QA reports."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(EXPORT_COLUMNS)
    for c in _filtered(db, severity, category, status, q).all():
        writer.writerow([_cell(getattr(c, col)) for col in EXPORT_COLUMNS])
    return StreamingResponse(
        iter([buf.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="complaints.csv"'},
    )


@app.get("/complaints/stats")
def complaint_stats(db: Session = Depends(get_db)):
    rows = db.query(Complaint.category, Complaint.severity, Complaint.status, Complaint.batch_number).all()
    batches = Counter(r.batch_number for r in rows if r.batch_number)
    return {
        "total": len(rows),
        "open": sum(r.status != "Closed" for r in rows),
        "by_category": dict(Counter(r.category for r in rows)),
        "by_severity": dict(Counter(r.severity for r in rows)),
        # the same batch named in 2+ complaints may need a batch investigation
        "repeat_batches": {b: n for b, n in batches.items() if n > 1},
    }


@app.get("/complaints/{complaint_id}", response_model=ComplaintOut)
def get_complaint(complaint_id: int, db: Session = Depends(get_db)):
    record = db.get(Complaint, complaint_id)
    if record is None:
        raise HTTPException(404, "Complaint not found")
    return record


@app.patch("/complaints/{complaint_id}", response_model=ComplaintOut)
def update_complaint(complaint_id: int, changes: ComplaintUpdate, db: Session = Depends(get_db)):
    record = db.get(Complaint, complaint_id)
    if record is None:
        raise HTTPException(404, "Complaint not found")
    for field, value in changes.model_dump(exclude_none=True).items():
        setattr(record, field, value)
    db.commit()
    db.refresh(record)
    return record
