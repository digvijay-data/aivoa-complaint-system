import json
from types import SimpleNamespace

from app.samples import SAMPLES
from app.workflow import analyze


class FakeGroq:
    """Mimics groq.Groq().chat.completions.create, returning queued JSON answers."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.prompts = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.prompts.append(kwargs["messages"][0]["content"])
        content = self.answers.pop(0)
        if isinstance(content, Exception):
            raise content
        msg = SimpleNamespace(content=content if isinstance(content, str) else json.dumps(content))
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])


EXTRACTED = {
    "customer_name": "Priya Sharma", "product_name": "Amoxicillin", "product_strength": "500 mg",
    "batch_number": "AMX-2391", "manufacturing_date": "01/2025", "expiry_date": "12/2026",
    "quantity_affected": "unknown", "complaint_date": "12 March 2026",
    "complaint_description": "Child developed rash and lip swelling after two capsules.",
}


def test_offline_mode_uses_rules():
    result = analyze(SAMPLES["adverse"])
    assert result["mode"] == "rules"
    assert result["category"] == "Adverse Event" and result["severity"] == "High"


def test_llm_mode_normalises_output():
    fake = FakeGroq(EXTRACTED, {"category": "adverse event", "severity": "HIGH", "priority": "high",
                                "adverse_event": True, "rationale": "Possible allergic reaction."})
    result = analyze(SAMPLES["adverse"], client=fake)
    assert result["mode"] == "llm"
    assert result["category"] == "Adverse Event" and result["severity"] == "High"
    assert result["quantity_affected"] == ""  # "unknown" is cleaned to empty
    assert result["complaint_description"].startswith("Child developed")
    assert len(fake.prompts) == 2 and "Amoxicillin" in fake.prompts[1]


def test_safety_net_overrides_llm_underrating():
    fake = FakeGroq(EXTRACTED, {"category": "Packaging", "severity": "Low", "priority": "Low",
                                "adverse_event": False, "rationale": "Minor issue."})
    result = analyze(SAMPLES["adverse"], client=fake)
    assert result["category"] == "Adverse Event"
    assert result["severity"] == "High" and result["priority"] == "High"
    assert "Raised to High by safety rules" in result["rationale"]


def test_invalid_llm_values_fall_back_to_rules():
    fake = FakeGroq(EXTRACTED, {"category": "Spaceship", "severity": "Extreme", "priority": "??"})
    result = analyze(SAMPLES["quality"], client=fake)
    assert result["category"] == "Product Quality"
    assert result["severity"] == "Medium"


def test_llm_failure_falls_back_to_rules():
    fake = FakeGroq(RuntimeError("Groq is down"))
    result = analyze(SAMPLES["delivery"], client=fake)
    assert result["mode"] == "rules"
    assert result["category"] == "Delivery"


def test_malformed_llm_json_falls_back():
    fake = FakeGroq("not json at all")
    result = analyze(SAMPLES["packaging"], client=fake)
    assert result["mode"] == "rules" and result["category"] == "Packaging"
