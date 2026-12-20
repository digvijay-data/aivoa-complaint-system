import pytest

from app.rules import assess, extract_fields
from app.samples import SAMPLES


def test_extracts_all_fields_from_adverse_sample():
    f = extract_fields(SAMPLES["adverse"])
    assert f["customer_name"] == "Priya Sharma"
    assert f["product_name"] == "Amoxicillin"
    assert f["product_strength"] == "500 mg"
    assert f["batch_number"] == "AMX-2391"
    assert f["manufacturing_date"] == "01/2025"
    assert f["expiry_date"] == "12/2026"
    assert f["complaint_date"] == "12 March 2026"


def test_extracts_labelled_fields_across_lines():
    f = extract_fields(SAMPLES["quality"])
    assert f["customer_name"] == "Rahul Verma"
    assert f["complaint_date"] == "03/04/2026"
    assert f["quantity_affected"] == "3 strips"
    assert f["batch_number"] == "PCM6502207"


def test_strength_is_not_mistaken_for_quantity():
    f = extract_fields("Bought Ibuprofen 400 mg tablets yesterday, they smell bad.")
    assert f["product_strength"] == "400 mg"
    assert f["quantity_affected"] == ""


def test_liquid_strength_and_title_name():
    f = extract_fields(SAMPLES["contamination"])
    assert f["product_strength"] == "200 mg/5 ml"
    assert f["customer_name"] == "Dr. Meera Iyer"
    assert f["quantity_affected"] == "12 bottles"


@pytest.mark.parametrize("key,category,severity,priority", [
    ("adverse", "Adverse Event", "High", "High"),
    ("contamination", "Product Quality", "High", "High"),
    ("quality", "Product Quality", "Medium", "Medium"),
    ("packaging", "Packaging", "Medium", "Medium"),
    ("delivery", "Delivery", "Low", "Low"),
])
def test_sample_risk(key, category, severity, priority):
    f = extract_fields(SAMPLES[key])
    r = assess(SAMPLES[key], f["quantity_affected"])
    assert (r["category"], r["severity"], r["priority"]) == (category, severity, priority)
    assert r["rationale"].startswith(severity)


def test_adverse_event_flag_and_red_flags():
    r = assess(SAMPLES["adverse"])
    assert r["adverse_event"] is True
    assert {"skin reaction", "hospital visit"} <= set(r["red_flags"])


def test_large_quantity_raises_priority():
    r = assess("The carton was dented.", "40 boxes")
    assert r["severity"] == "Low" and r["priority"] == "Medium"


def test_nothing_recognised_is_other_low():
    r = assess("I would like to know your office opening hours please.")
    assert (r["category"], r["severity"], r["red_flags"]) == ("Other", "Low", [])
