from pathlib import Path

from app.samples import SAMPLES

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "samples"


def _save(client, key):
    analysis = client.post("/analyze-complaint", json={"complaint_text": SAMPLES[key]}).json()
    payload = {k: v for k, v in analysis.items() if k not in {"red_flags", "mode"}}
    r = client.post("/complaints", json=payload)
    assert r.status_code == 201
    return r.json()["complaint_id"]


def test_health(client):
    assert client.get("/health").json() == {"status": "healthy", "mode": "rules"}


def test_analyze_complaint(client):
    r = client.post("/analyze-complaint", json={"complaint_text": SAMPLES["quality"]})
    assert r.status_code == 200
    body = r.json()
    assert body["product_name"] == "Paracetamol" and body["severity"] == "Medium"
    assert "discolouration" in body["red_flags"]


def test_analyze_rejects_short_text(client):
    assert client.post("/analyze-complaint", json={"complaint_text": "bad"}).status_code == 422


def test_analyze_pdf(client):
    pdf = (SAMPLES_DIR / "complaint_adverse.pdf").read_bytes()
    r = client.post("/analyze-pdf", files={"file": ("c.pdf", pdf, "application/pdf")})
    assert r.status_code == 200
    body = r.json()
    assert body["batch_number"] == "AMX-2391" and body["category"] == "Adverse Event"


def test_analyze_pdf_rejects_non_pdf(client):
    r = client.post("/analyze-pdf", files={"file": ("c.txt", b"hello there", "text/plain")})
    assert r.status_code == 400


def test_save_list_filter_and_get(client):
    ids = [_save(client, k) for k in ("adverse", "quality", "delivery")]
    all_rows = client.get("/complaints").json()
    assert [row["id"] for row in all_rows] == sorted(ids, reverse=True)
    high = client.get("/complaints", params={"severity": "High"}).json()
    assert [row["product_name"] for row in high] == ["Amoxicillin"]
    found = client.get("/complaints", params={"q": "pcm650"}).json()
    assert len(found) == 1 and found[0]["customer_name"] == "Rahul Verma"
    one = client.get(f"/complaints/{ids[0]}").json()
    assert one["status"] == "Open" and one["adverse_event"] is True


def test_save_validates_enums(client):
    bad = {"product_name": "X", "complaint_description": "y", "category": "Spaceship",
           "severity": "High", "priority": "High"}
    assert client.post("/complaints", json=bad).status_code == 422


def test_update_status_and_stats(client):
    cid = _save(client, "adverse")
    _save(client, "adverse")
    _save(client, "packaging")
    r = client.patch(f"/complaints/{cid}", json={"status": "Under Investigation"})
    assert r.status_code == 200 and r.json()["status"] == "Under Investigation"
    stats = client.get("/complaints/stats").json()
    assert stats["total"] == 3 and stats["open"] == 3
    assert stats["by_category"] == {"Adverse Event": 2, "Packaging": 1}
    assert stats["repeat_batches"] == {"AMX-2391": 2}
    assert client.patch("/complaints/999", json={"status": "Closed"}).status_code == 404
    assert client.get("/complaints/999").status_code == 404
