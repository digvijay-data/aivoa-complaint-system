"""Score the complaint pipeline on a hand-labelled set of 30 complaints.

Usage:  python -m app.evaluate [--out ../reports]

eval/complaints.json holds realistic complaints (fictional people) written in different
styles: emails, labelled forms, pharmacist and doctor reports. Each has the expected
fields, category and severity. The script runs the same workflow as the API (rules mode
without GROQ_API_KEY, LLM mode with it) and reports:
  - field accuracy for each of the 8 extracted fields (exact match after normalising
    case, spaces and date format; an empty expected field must also come back empty)
  - category and severity accuracy, with a confusion matrix
  - adverse-event recall: every adverse event must be caught (the safety-critical metric)
"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from app.rules import normalize_date
from app.schemas import CATEGORIES
from app.workflow import analyze

BACKEND = Path(__file__).resolve().parents[1]
DATASETS = {
    # used while improving the rules
    "dev": BACKEND / "eval" / "complaints.json",
    # written after the rules were final and never used to change them: the honest score
    "holdout": BACKEND / "eval" / "complaints_holdout.json",
}
FIELDS = ("customer_name", "product_name", "product_strength", "batch_number",
          "manufacturing_date", "expiry_date", "quantity_affected", "complaint_date")
DATE_FIELDS = {"manufacturing_date", "expiry_date", "complaint_date"}


def _norm(field: str, value: str) -> str:
    value = (value or "").strip()
    if field in DATE_FIELDS and value:
        return normalize_date(value) or value.lower()
    value = re.sub(r"\s+", " ", value.lower()).strip(" .,;:")
    return re.sub(r"\b(mr|mrs|ms|dr)\.?\s", r"\1. ", value)


def evaluate(cases: list[dict]) -> dict:
    field_hits = Counter()
    cat_hits = sev_hits = 0
    adverse_total = adverse_caught = false_alarms = 0
    confusion = {c: Counter() for c in CATEGORIES}
    errors = []
    for case in cases:
        result = analyze(case["text"])
        gold = case["gold"]
        for f in FIELDS:
            if _norm(f, result.get(f, "")) == _norm(f, gold[f]):
                field_hits[f] += 1
            else:
                errors.append({"id": case["id"], "field": f, "expected": gold[f], "got": result.get(f, "")})
        cat_hits += result["category"] == gold["category"]
        sev_hits += result["severity"] == gold["severity"]
        confusion[gold["category"]][result["category"]] += 1
        for f in ("category", "severity"):
            if result[f] != gold[f]:
                errors.append({"id": case["id"], "field": f, "expected": gold[f], "got": result[f]})
        if gold["category"] == "Adverse Event":
            adverse_total += 1
            adverse_caught += bool(result["adverse_event"])
        else:
            false_alarms += bool(result["adverse_event"])
    n = len(cases)
    per_field = {f: round(field_hits[f] / n, 3) for f in FIELDS}
    return {
        "complaints": n,
        "mode": result["mode"] if cases else "rules",
        "field_accuracy": per_field,
        "all_fields_accuracy": round(sum(field_hits.values()) / (n * len(FIELDS)), 3),
        "category_accuracy": round(cat_hits / n, 3),
        "severity_accuracy": round(sev_hits / n, 3),
        "adverse_event_recall": round(adverse_caught / max(adverse_total, 1), 3),
        "adverse_event_false_alarms": false_alarms,
        "confusion": {k: dict(v) for k, v in confusion.items()},
        "errors": errors,
    }


def to_markdown(r: dict) -> str:
    lines = [f"Evaluated {r['complaints']} labelled complaints in **{r['mode']}** mode.", "",
             "| Metric | Score |", "|---|---|"]
    lines += [f"| {f.replace('_', ' ').capitalize()} | {v:.0%} |" for f, v in r["field_accuracy"].items()]
    lines += [f"| **All 8 fields** | **{r['all_fields_accuracy']:.0%}** |",
              f"| **Category** | **{r['category_accuracy']:.0%}** |",
              f"| **Severity** | **{r['severity_accuracy']:.0%}** |",
              f"| **Adverse-event recall** | **{r['adverse_event_recall']:.0%}** |",
              f"| Adverse-event false alarms | {r['adverse_event_false_alarms']} |", "",
              "Category confusion matrix (rows = expected, columns = predicted):", "",
              "| expected \\ predicted | " + " | ".join(CATEGORIES) + " |",
              "|---" * (len(CATEGORIES) + 1) + "|"]
    for gold, row in r["confusion"].items():
        lines.append(f"| {gold} | " + " | ".join(str(row.get(c, 0)) for c in CATEGORIES) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=str(BACKEND.parent / "reports"))
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report, results = [], {}
    for name, path in DATASETS.items():
        result = evaluate(json.loads(path.read_text(encoding="utf-8")))
        results[name] = result
        report.append(f"## {name} set\n\n{to_markdown(result)}\n")
        print(f"\n== {name} set ==\n{to_markdown(result)}")
        for e in result["errors"]:
            print(f"  miss #{e['id']:>3} {e['field']:<19} expected {e['expected']!r:<24} got {e['got']!r}")
    (out / "eval_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (out / "eval_results.md").write_text("\n".join(report), encoding="utf-8")


if __name__ == "__main__":
    main()
