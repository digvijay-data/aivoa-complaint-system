"""Create the sample complaint PDFs in samples/ (used by the PDF upload demo and tests)."""

import sys
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.samples import SAMPLES  # noqa: E402

LETTERS = {
    "adverse": ("Complaint about adverse reaction", SAMPLES["adverse"]),
    "contamination": ("Product quality complaint - visible particles", SAMPLES["contamination"]),
}

for key, (subject, body) in LETTERS.items():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Customer Complaint Form", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Subject: {subject}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.multi_cell(0, 6, body)
    out = ROOT / "samples" / f"complaint_{key}.pdf"
    pdf.output(str(out))
    print("wrote", out)
