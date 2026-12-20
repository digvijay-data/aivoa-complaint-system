"""Find earlier complaints that look like the same problem.

Two signals, both explainable to a reviewer:
  - same batch number (and product): several reports on one batch may need a batch
    investigation, even when the wording differs
  - similar wording: word-overlap (Jaccard) of the complaint texts, so the same email
    sent twice, or forwarded by a pharmacist, is caught before it is logged again
"""

import re

from sqlalchemy.orm import Session

from app.models import Complaint

STOP = set("""a an the and or of to in on at by for with from is are was were be been it its this that these
those i my me we our you your he she his her they them their please have has had after before when
what which who as not no but so if than then there also very just only""".split())
DUPLICATE_AT = 0.6    # this similar = probably the same report
RELATED_AT = 0.3      # this similar = worth a look


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if w not in STOP and len(w) > 1}


def similarity(a: str, b: str) -> float:
    wa, wb = words(a), words(b)
    return len(wa & wb) / len(wa | wb) if wa and wb else 0.0


def _same(a: str | None, b: str | None) -> bool:
    return bool(a and b and a.strip().lower() == b.strip().lower())


def find_similar(db: Session, product_name: str = "", batch_number: str = "", text: str = "",
                 exclude_id: int | None = None, limit: int = 5) -> list[dict]:
    matches = []
    for c in db.query(Complaint).order_by(Complaint.id.desc()).limit(2000):
        if c.id == exclude_id:
            continue
        sim = similarity(text, c.complaint_description)
        same_batch = _same(batch_number, c.batch_number)
        same_product = _same(product_name, c.product_name)
        if sim >= DUPLICATE_AT:
            verdict, reason = "Likely duplicate", f"{sim:.0%} of the wording matches"
        elif same_batch:
            verdict = "Same batch"
            reason = f"Also about batch {c.batch_number}"
            if sim >= RELATED_AT:
                reason += f" ({sim:.0%} similar wording)"
        elif sim >= RELATED_AT and same_product:
            verdict, reason = "Similar", f"Same product, {sim:.0%} similar wording"
        else:
            continue
        matches.append({
            "id": c.id, "verdict": verdict, "reason": reason, "similarity": round(sim, 2),
            "product_name": c.product_name, "batch_number": c.batch_number,
            "severity": c.severity, "status": c.status,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        })
    order = {"Likely duplicate": 0, "Same batch": 1, "Similar": 2}
    matches.sort(key=lambda m: (order[m["verdict"]], -m["similarity"]))
    return matches[:limit]
