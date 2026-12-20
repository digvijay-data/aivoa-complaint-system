"""LangGraph workflow: extract -> assess risk -> validate & merge.

With GROQ_API_KEY set, extraction and risk assessment use a Groq-hosted Llama model with
JSON output. Without a key (or if the LLM call fails) the rule engine in app/rules.py does
the work, so the API always answers. The rule engine also acts as a safety net on LLM
output: an adverse reaction or contamination in the text forces High severity.
"""

import json
import logging
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app import config, rules
from app.schemas import CATEGORIES, EXTRACTED_FIELDS, LEVELS, Analysis

log = logging.getLogger(__name__)
LEVEL_RANK = {"Low": 0, "Medium": 1, "High": 2}

EXTRACT_PROMPT = """You are a pharmaceutical customer complaint intake assistant.
Extract these fields from the complaint. Use "" when a field is not stated; never guess.

Complaint:
{text}

Return ONLY a JSON object with the keys:
customer_name, product_name, product_strength, batch_number, manufacturing_date,
expiry_date, quantity_affected, complaint_date, complaint_description
(complaint_description = a one or two sentence neutral summary of the problem)."""

RISK_PROMPT = """You are a pharmaceutical complaint risk assessor.

Complaint fields:
{fields}

Original text:
{text}

Classify it. Rules:
- category: one of {categories}. Any possible harm to a patient (rash, swelling,
  breathing difficulty, hospital visit...) is an "Adverse Event".
- severity: Low, Medium or High. Adverse events and contamination/mix-ups are High.
- priority: Low, Medium or High.
- adverse_event: true or false.
- rationale: one sentence explaining the severity.

Return ONLY JSON: {{"category": "...", "severity": "...", "priority": "...",
"adverse_event": false, "rationale": "..."}}"""


class ComplaintState(TypedDict, total=False):
    complaint_text: str
    extracted_data: dict
    risk_data: dict
    final_data: dict
    mode: str


def get_client():
    if not config.GROQ_API_KEY:
        return None
    from groq import Groq

    return Groq(api_key=config.GROQ_API_KEY)


def _chat_json(client, prompt: str) -> dict:
    response = client.chat.completions.create(
        model=config.GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        response_format={"type": "json_object"},
    )
    data = json.loads(response.choices[0].message.content)
    if not isinstance(data, dict):
        raise ValueError("LLM did not return a JSON object")
    return data


def _clean(value: Any) -> str:
    text = "" if value is None else str(value).strip()
    return "" if text.lower() in {"unknown", "n/a", "na", "none", "null", "not mentioned", "not stated"} else text


def _pick(value: Any, allowed: tuple[str, ...], default: str) -> str:
    text = _clean(value).lower()
    for option in allowed:
        if option.lower() == text:
            return option
    return default


def build_workflow(client=None):
    """Compile the graph. Pass a client to override the Groq client (used in tests)."""

    def extract_information(state: ComplaintState):
        text = state["complaint_text"]
        llm = client if client is not None else get_client()
        if llm is not None:
            try:
                data = _chat_json(llm, EXTRACT_PROMPT.format(text=text))
                return {"extracted_data": {k: _clean(data.get(k)) for k in EXTRACTED_FIELDS}, "mode": "llm"}
            except Exception:
                log.exception("LLM extraction failed, falling back to rules")
        return {"extracted_data": rules.extract_fields(text), "mode": "rules"}

    def assess_risk(state: ComplaintState):
        text = state["complaint_text"]
        llm = client if client is not None else get_client()
        if state.get("mode") == "llm" and llm is not None:
            try:
                data = _chat_json(llm, RISK_PROMPT.format(
                    fields=json.dumps(state["extracted_data"]), text=text, categories=", ".join(CATEGORIES)))
                return {"risk_data": data}
            except Exception:
                log.exception("LLM risk assessment failed, falling back to rules")
        return {"risk_data": rules.assess(text, state["extracted_data"].get("quantity_affected", ""))}

    def create_final_data(state: ComplaintState):
        text = state["complaint_text"]
        extracted = dict(state["extracted_data"])
        if not extracted.get("complaint_description"):
            extracted["complaint_description"] = text.strip()[:2000]
        risk = state["risk_data"]
        safety = rules.assess(text, extracted.get("quantity_affected", ""))

        category = _pick(risk.get("category"), CATEGORIES, safety["category"])
        severity = _pick(risk.get("severity"), LEVELS, safety["severity"])
        priority = _pick(risk.get("priority"), LEVELS, safety["priority"])
        adverse = bool(risk.get("adverse_event")) or safety["adverse_event"]
        rationale = _clean(risk.get("rationale")) or safety["rationale"]

        # Safety net: never let the LLM under-rate a patient-safety signal.
        if LEVEL_RANK[safety["severity"]] > LEVEL_RANK[severity]:
            severity = safety["severity"]
            rationale += f" (Raised to {severity} by safety rules: {', '.join(safety['red_flags'])}.)"
        if safety["adverse_event"]:
            category = "Adverse Event"
        if LEVEL_RANK[severity] > LEVEL_RANK[priority]:
            priority = severity

        final = Analysis(
            **{k: _clean(extracted.get(k)) for k in EXTRACTED_FIELDS},
            category=category, severity=severity, priority=priority, adverse_event=adverse,
            rationale=rationale.strip(), red_flags=safety["red_flags"], mode=state.get("mode", "rules"),
        )
        return {"final_data": final.model_dump()}

    graph = StateGraph(ComplaintState)
    graph.add_node("extract_information", extract_information)
    graph.add_node("assess_risk", assess_risk)
    graph.add_node("create_final_data", create_final_data)
    graph.add_edge(START, "extract_information")
    graph.add_edge("extract_information", "assess_risk")
    graph.add_edge("assess_risk", "create_final_data")
    graph.add_edge("create_final_data", END)
    return graph.compile()


complaint_workflow = build_workflow()


def analyze(text: str, client=None) -> dict:
    workflow = complaint_workflow if client is None else build_workflow(client)
    return workflow.invoke({"complaint_text": text})["final_data"]
