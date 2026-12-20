"""Fill the database with the five sample complaints (plus a repeat batch) for a demo.

Usage (from backend/):  python scripts/seed_demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import Complaint  # noqa: E402
from app.samples import SAMPLES  # noqa: E402
from app.workflow import analyze  # noqa: E402

REPEAT = ("Reported by Kavita Rao: my mother had itching and dizziness after Amoxicillin 500 mg capsules, "
          "batch AMX-2391, on 20 March 2026. 1 strip used.")

Base.metadata.create_all(bind=engine)
with SessionLocal() as db:
    for text in [SAMPLES["delivery"], SAMPLES["packaging"], SAMPLES["quality"], SAMPLES["adverse"],
                 SAMPLES["contamination"], REPEAT]:
        result = analyze(text)
        result.pop("red_flags")
        result.pop("mode")
        db.add(Complaint(**result))
    db.commit()
    print("Seeded", db.query(Complaint).count(), "complaints")
