import json

from app.evaluate import DATASETS, evaluate, to_markdown
from app.rules import normalize_date


def test_normalize_date_formats():
    assert normalize_date("12/2026") == "2026-12"
    assert normalize_date("03/04/2026") == "2026-04-03"
    assert normalize_date("2 June 2026") == "2026-06-02"
    assert normalize_date("Dec 2027") == "2027-12"
    assert normalize_date("June 2, 2026") == "2026-06-02"
    assert normalize_date("15/13/2026") == ""
    assert normalize_date("soon") == ""


def test_rules_meet_quality_bar_on_holdout():
    """Held-out complaints were never used to tune the rules; guard against regressions."""
    r = evaluate(json.loads(DATASETS["holdout"].read_text(encoding="utf-8")))
    assert r["adverse_event_recall"] == 1.0          # safety: never miss an adverse event
    assert r["all_fields_accuracy"] >= 0.9
    assert r["category_accuracy"] >= 0.75
    assert "Adverse-event recall" in to_markdown(r)


def test_dev_set_scores():
    r = evaluate(json.loads(DATASETS["dev"].read_text(encoding="utf-8")))
    assert r["complaints"] == 30
    assert r["adverse_event_recall"] == 1.0 and r["adverse_event_false_alarms"] == 0
    assert r["category_accuracy"] >= 0.95
