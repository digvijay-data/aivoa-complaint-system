# AIVOA Complaint Management System

**AI-assisted intake and risk triage for pharmaceutical product complaints: paste an email or upload a PDF, get the product, batch and dates extracted, a category / severity / priority with a reason, an adverse-event flag, and a searchable complaint register.**

A React front end talks to a FastAPI back end that runs a three-step **LangGraph** workflow. With a Groq API key, a Llama model does the extraction and risk assessment in JSON mode; without one, a rule engine does it offline. Either way a **safety net** re-checks the text: a possible adverse drug reaction or contamination is never rated below High severity, whatever the LLM said. Complaints are stored in PostgreSQL (SQLite for local development).

![Tests](https://img.shields.io/badge/tests-33%20passing-brightgreen) ![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![FastAPI](https://img.shields.io/badge/API-FastAPI-009688) ![LangGraph](https://img.shields.io/badge/workflow-LangGraph-1C3C3C) ![Groq](https://img.shields.io/badge/LLM-Groq%20Llama%20(optional)-F55036) ![React](https://img.shields.io/badge/UI-React%2019%20%2B%20Vite-61DAFB) ![PostgreSQL](https://img.shields.io/badge/DB-PostgreSQL-336791) ![License](https://img.shields.io/badge/license-MIT-lightgrey)

[Problem](#the-problem) · [Solution](#how-it-solves-it) · [What's new in v2](#whats-new-in-v2) · [Tech stack](#tech-stack) · [Results](#results) · [Architecture](#architecture) · [Run it](#quick-start) · [API](#api)

![Adverse-event complaint analysed and flagged](docs/images/adverse_event.png)

<details>
<summary>▶️ <b>Watch a short demo</b> (register → adverse reaction → quality defect → late delivery → PDF upload → save → batch search)</summary>

![Animated demo](docs/images/demo.gif)

</details>

---

## The problem

Pharmaceutical companies receive product complaints by email, phone notes and scanned letters. Quality and pharmacovigilance teams must log each one, find the product, batch and expiry, and decide how serious it is. Doing this by hand is slow, and the costly mistake is missing a **patient-safety signal**: a rash or hospital visit hidden in a long email about a "packaging problem" has to be treated as a possible adverse drug reaction, and two complaints about the same batch may mean a batch investigation.

## How it solves it

1. **Intake**: paste free text or upload a text-based PDF (read with `pypdf`, size and type checked).
2. **Extract** (LangGraph node 1): customer/reporter, product, strength, batch/lot, manufacturing and expiry dates, quantity affected, complaint date, description. LLM in JSON mode, or regular expressions offline (handles `500 mg`, `200 mg/5 ml`, `Batch No: AMX-2391`, `Exp: Nov 2026`, `12 March 2026`, and doesn't mistake "500 mg capsules" for a quantity).
3. **Assess risk** (node 2): category (Adverse Event, Product Quality, Packaging, Delivery, Other), severity, priority, adverse-event flag and a one-sentence rationale.
4. **Validate and apply the safety net** (node 3): LLM values are mapped onto the allowed options, "unknown" becomes empty, and the rule engine re-reads the text. If it finds an adverse-reaction signal (rash, swelling, breathing difficulty, hospital...) or contamination/mix-up/counterfeit, severity and priority are raised to High and the category to Adverse Event where relevant, with the reason appended. If the LLM call fails or returns bad JSON, the rules answer instead.
5. **Review and save**: every extracted field is editable before saving.
6. **Duplicate check**: before saving, earlier complaints are compared with the new one: the same batch number, or similar wording (word-overlap score). A re-sent email shows as *Likely duplicate*, another report on the batch as *Same batch*, so it isn't logged twice and batch signals aren't missed.
7. **Track**: the register shows totals, open complaints, High-severity and adverse-event counts, **repeat batches** (the same batch in 2+ complaints), search by product/batch/customer, a severity filter, a status per complaint (Open → Under Investigation → Closed), and **Export CSV** of the filtered register for QA reports.

## What's new in v2

| Before (v1) | Now (v2) |
|---|---|
| Accuracy shown only on 5 samples | **Measured** on 45 hand-labelled complaints: field-level, category and severity accuracy, adverse-event recall, confusion matrix (`python -m app.evaluate`) |
| Rules missed some wording | Rules fixed on a dev set: dates no longer read inside batch codes (`DL650-0912`), "our hospital pharmacy" no longer counts as a hospital visit, wrong-label mix-ups are critical, `IU/ml` strengths, "Thanks, Name" sign-offs |
| Repeat batches counted only in stats | **Duplicate / same-batch check** before saving (API `POST /complaints/similar`, shown in the review panel) |
| No export | **CSV export** of the register with the current filters (formula-injection safe) |
| 26 tests | **33 tests**, including a quality gate on the held-out set |

## Tech stack

| Layer | Tools |
|---|---|
| Front end | React 19, Vite, plain CSS (no UI kit), oxlint |
| API | FastAPI, Pydantic v2 (enum-validated schemas), Uvicorn |
| AI workflow | LangGraph (3-node graph), Groq `llama-3.1-8b-instant` in JSON mode (optional) |
| Offline engine | Regex extraction + keyword risk rules (`backend/app/rules.py`) |
| Documents | pypdf |
| Database | PostgreSQL via SQLAlchemy 2 (SQLite fallback), Docker Compose |
| Quality | labelled 45-complaint evaluation, pytest (33 tests), ruff, GitHub Actions (Python 3.10/3.12 + front-end lint and build) |

## Results

### Accuracy on labelled complaints (offline rules mode)

[`backend/eval/`](backend/eval/) holds 45 realistic complaints (fictional people) in different styles: emails, labelled forms, pharmacist and doctor reports. Each is labelled with the 8 expected fields, the category and the severity. They are split in two so the score is honest:

- **dev set (30)**: used to find and fix weaknesses in the rules.
- **held-out set (15)**: written after the rules were final and never used to change them.

| Metric | v1 rules on dev set | v2 rules on dev set | **v2 on held-out set** |
|---|---|---|---|
| All 8 fields extracted exactly | 95% | 100% | **98%** |
| Category | 90% | 100% | **80%** |
| Severity | 93% | 100% | **87%** |
| Adverse-event recall (safety-critical) | 100% | 100% | **100%** |
| Adverse-event false alarms | 1 | 0 | **0** |

Every adverse event in both sets is caught, which is what matters most for patient safety. The held-out misses show the limits of keyword rules: *"still not been received"* and *"did not work at all"* are wordings the rules don't know (classified *Other*), a *cracked* bottle cap is read as a cracked-tablet defect instead of packaging, and in *"Vicks Action 500 tablets"* the brand number is mistaken for a quantity. LLM mode (`GROQ_API_KEY`) is meant for exactly this, with the rules kept as a safety net. Full output: [`reports/eval_results.md`](reports/eval_results.md).

### Sample complaints

The five sample complaints in [`backend/app/samples.py`](backend/app/samples.py) (fictional people) are analysed offline and checked by the tests:

| Sample | Category | Severity | Priority | Fields extracted |
|---|---|---|---|---|
| Rash and lip swelling after Amoxicillin 500 mg, hospital visit | **Adverse Event** ⚠ | High | High | name, product, strength, batch, mfg, expiry, complaint date, quantity |
| Black particles in Azithromycin 200 mg/5 ml suspension, 12 bottles | Product Quality | High | High | reporter (Dr.), product, liquid strength, batch, expiry, quantity |
| Discoloured, crumbling Paracetamol 650 mg tablets | Product Quality | Medium | Medium | all 8 fields from a multi-line form |
| Torn blister and broken carton seal, Cetirizine 10 mg | Packaging | Medium | Medium | name (from sign-off), product, strength, lot, quantity |
| Metformin delivered 6 days late | Delivery | Low | Low | name, product, strength, date, quantity |

What the tests cover:

- **Extraction** of every field on all samples, including names across line breaks and titles (Dr.), liquid strengths and strengths that look like quantities.
- **LLM path with a fake Groq client**: output normalised (`"HIGH"` → `High`, `"unknown"` → empty), the extracted fields passed to the risk prompt.
- **Safety net**: an LLM that calls an adverse reaction "Packaging / Low" is overruled to Adverse Event / High.
- **Fallbacks**: LLM exception, malformed JSON, and out-of-range values all fall back to the rules.
- **Evaluation gate**: on the held-out set, adverse-event recall must stay 100%, field accuracy ≥ 90% and category accuracy ≥ 75%.
- **Duplicates and export**: a re-sent complaint is a *Likely duplicate*, another report on the batch is *Same batch*, unrelated complaints have no match; CSV export respects filters and neutralises `=HYPERLINK(...)`-style cells.
- **API**: analyse text and PDF, reject non-PDFs and short text, save with enum validation, list, search, filter, get, update status, stats with repeat-batch detection, 404s.

| Product quality defect | PDF upload of a contamination report |
|---|---|
| ![Quality](docs/images/product_quality.png) | ![PDF](docs/images/pdf_upload.png) |

![Register with stats and repeat batches](docs/images/register.png)

## Architecture

![Architecture](docs/images/architecture.png)

## Project structure

```text
aivoa-complaint-system/
├── backend/
│   ├── app/
│   │   ├── main.py        # FastAPI routes
│   │   ├── workflow.py    # LangGraph: extract → assess_risk → create_final_data (+ safety net)
│   │   ├── rules.py       # offline extraction and risk rules, date normalising
│   │   ├── duplicates.py  # same-batch / similar-wording check
│   │   ├── evaluate.py    # accuracy on the labelled complaints
│   │   ├── schemas.py     # Pydantic models, allowed categories/levels/statuses
│   │   ├── models.py      # SQLAlchemy Complaint table
│   │   ├── database.py · config.py · samples.py
│   ├── eval/              # labelled complaints: dev (30) and held-out (15)
│   ├── scripts/           # seed_demo.py, make_sample_pdfs.py
│   ├── tests/             # pytest suite
│   ├── Dockerfile · requirements*.txt · .env.example
├── frontend/              # React + Vite (src/App.jsx, api.js, samples.js)
├── samples/               # sample complaint PDFs
├── reports/               # evaluation output
├── docker-compose.yml     # PostgreSQL + API
└── .github/workflows/ci.yml
```

## Quick start

**Back end** (works offline with SQLite, no keys needed):

```bash
git clone https://github.com/digvijay-data/aivoa-complaint-system.git
cd aivoa-complaint-system/backend
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # optional: GROQ_API_KEY for LLM mode, DATABASE_URL for PostgreSQL
python scripts/seed_demo.py # optional: 6 demo complaints
uvicorn app.main:app --reload   # http://127.0.0.1:8000/docs
```

**Front end**:

```bash
cd frontend
npm install
npm run dev                 # http://localhost:5173
```

**PostgreSQL with Docker**: `docker compose up --build` starts Postgres and the API on port 8000; then run the front end as above.

**Tests**: `cd backend && pip install -r requirements-dev.txt && pytest -q`

**Evaluation**: `cd backend && python -m app.evaluate` (prints accuracy tables and every miss; with `GROQ_API_KEY` set it scores LLM mode).

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Status and mode (`llm` or `rules`) |
| POST | `/analyze-complaint` | `{"complaint_text": "..."}` → extracted fields + risk |
| POST | `/analyze-pdf` | multipart `file` (PDF ≤ 5 MB) → same |
| POST | `/complaints` | Save a reviewed complaint → `{"complaint_id": 7, "possible_duplicates": [...]}` |
| POST | `/complaints/similar` | `{product_name, batch_number, complaint_description}` → earlier related complaints with verdict and reason |
| GET | `/complaints/export.csv` | The register as CSV (same filters as the list) |
| GET | `/complaints` | List; filters `severity`, `category`, `status`, `q` (product/batch/customer) |
| GET | `/complaints/{id}` | One complaint |
| PATCH | `/complaints/{id}` | Update status, severity, priority or category |
| GET | `/complaints/stats` | Totals, by category/severity, repeat batches |

```bash
curl -X POST http://127.0.0.1:8000/analyze-complaint -H "Content-Type: application/json" \
  -d '{"complaint_text": "My name is Priya Sharma. Amoxicillin 500 mg, Batch No: AMX-2391. My son developed a rash and swelling after 2 capsules."}'
```

```json
{
  "customer_name": "Priya Sharma", "product_name": "Amoxicillin", "product_strength": "500 mg",
  "batch_number": "AMX-2391", "category": "Adverse Event", "severity": "High", "priority": "High",
  "adverse_event": true, "red_flags": ["skin reaction", "swelling"],
  "rationale": "High severity: the patient reports a possible adverse drug reaction; this must be assessed for pharmacovigilance reporting. Signals: skin reaction, swelling.",
  "mode": "rules", "...": "..."
}
```

## Notes and limitations

- The screenshots show **offline rules mode** (no API key). With `GROQ_API_KEY` set, the LLM writes a short neutral description instead of copying the text, and handles wording the rules don't know; the safety net still applies.
- Scanned (image-only) PDFs need OCR first.
- This is a triage aid, not a validated GxP system: a qualified person should review every High-severity and adverse-event complaint.

## Future improvements

- Authentication and an audit trail of status changes (21 CFR Part 11 style).
- OCR for scanned PDFs; email inbox ingestion.
- MedDRA coding of adverse-event terms.
- Embedding-based duplicate detection for paraphrased complaints.
- Score LLM mode on the same labelled set and compare with the rules.

## Author

**Digvijay Chauhan** · [GitHub @digvijay-data](https://github.com/digvijay-data) · [LinkedIn](https://www.linkedin.com/in/digvijaychauhan219)

Licensed under the [MIT License](LICENSE).
