import os
import json

from typing import TypedDict
from dotenv import load_dotenv
from groq import Groq

from langgraph.graph import StateGraph, START, END


load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


class ComplaintState(TypedDict, total=False):
    complaint_text: str
    extracted_data: dict
    risk_data: dict
    final_data: dict


def extract_information(state: ComplaintState):

    prompt = f"""
You are a pharmaceutical customer complaint extraction assistant.

Extract information from this complaint:

{state["complaint_text"]}

Return ONLY JSON with these fields:

{{
    "customer_name": "unknown",
    "product_name": "unknown",
    "product_strength": "unknown",
    "batch_number": "unknown",
    "manufacturing_date": "unknown",
    "expiry_date": "unknown",
    "quantity_affected": "unknown",
    "complaint_date": "unknown",
    "complaint_description": "unknown"
}}
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        response_format={"type": "json_object"}
    )

    extracted = json.loads(
        response.choices[0].message.content
    )

    print("EXTRACTED DATA:")
    print(extracted)

    return {
        "extracted_data": extracted
    }


def assess_risk(state: ComplaintState):

    extracted = state["extracted_data"]

    prompt = f"""
You are a pharmaceutical complaint risk assessment assistant.

Complaint information:

{json.dumps(extracted)}

Classify the complaint.

Category must be one of:
Packaging
Product Quality
Delivery
Other

Severity must be:
Low
Medium
High

Priority must be:
Low
Medium
High

Return ONLY JSON:

{{
    "category": "Packaging",
    "severity": "Medium",
    "priority": "Medium"
}}
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        response_format={"type": "json_object"}
    )

    risk = json.loads(
        response.choices[0].message.content
    )

    print("RISK DATA:")
    print(risk)

    return {
        "risk_data": risk
    }


def create_final_data(state: ComplaintState):

    final_data = {
        **state["extracted_data"],
        **state["risk_data"]
    }

    print("FINAL DATA:")
    print(final_data)

    return {
        "final_data": final_data
    }


workflow = StateGraph(ComplaintState)

workflow.add_node(
    "extract_information",
    extract_information
)

workflow.add_node(
    "assess_risk",
    assess_risk
)

workflow.add_node(
    "create_final_data",
    create_final_data
)

workflow.add_edge(
    START,
    "extract_information"
)

workflow.add_edge(
    "extract_information",
    "assess_risk"
)

workflow.add_edge(
    "assess_risk",
    "create_final_data"
)

workflow.add_edge(
    "create_final_data",
    END
)

complaint_workflow = workflow.compile()