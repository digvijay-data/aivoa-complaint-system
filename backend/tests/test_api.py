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


def _store(client, **over):
    body = {"customer_name": "A", "product_name": "Amoxicillin", "batch_number": "AMX-2391",
            "complaint_description": "Severe rash and swelling of the lips after two capsules, went to hospital.",
            "category": "Adverse Event", "severity": "High", "priority": "High", "adverse_event": True}
    body.update(over)
    r = client.post("/complaints", json=body)
    assert r.status_code == 201
    return r.json()


def test_second_report_of_same_text_is_flagged_as_duplicate(client):
    first = _store(client)
    assert first["possible_duplicates"] == []
    second = _store(client)
    dup = second["possible_duplicates"][0]
    assert dup["id"] == first["complaint_id"] and dup["verdict"] == "Likely duplicate"


def test_same_batch_different_wording_is_flagged(client):
    _store(client)
    r = client.post("/complaints/similar", json={
        "product_name": "Amoxicillin", "batch_number": "amx-2391",
        "complaint_description": "Capsules are discoloured and smell bad."})
    assert r.status_code == 200
    assert r.json()[0]["verdict"] == "Same batch"


def test_unrelated_complaint_has_no_matches(client):
    _store(client)
    r = client.post("/complaints/similar", json={
        "product_name": "Metformin", "batch_number": "", "complaint_description": "Delivered 6 days late by courier."})
    assert r.json() == []


def test_export_csv_respects_filters_and_blocks_formulas(client):
    _store(client)
    _store(client, product_name="Cetirizine", batch_number="CTZ-1", category="Packaging", severity="Low",
          priority="Low", adverse_event=False, complaint_description="=HYPERLINK(\"http://x\") torn box")
    r = client.get("/complaints/export.csv?severity=Low")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    lines = r.text.strip().splitlines()
    assert lines[0].startswith("id,created_at,status")
    assert len(lines) == 2 and "Cetirizine" in lines[1]
    assert "'=HYPERLINK" in lines[1]
