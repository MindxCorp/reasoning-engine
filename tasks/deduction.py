# tasks/deduction.py
"""
Programmatic Deduction Task Generator.
Generates multi-step syllogistic, categorical, and first-order deductive reasoning tasks across 7 domains.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import DEDUCTION_BANKS, get_curriculum_bank_item


def generate_deduction_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(DEDUCTION_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "premises": template["premises"],
        "question": template["question"],
        "domain": dom_key
    }

    return {
        "task_id": task_id,
        "reasoning_type": "deduction",
        "reasoning_subtype": "syllogistic_deduction",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Use deductive reasoning to derive the strictly necessary conclusion from premises in the {dom_key} domain.",
        "complexity_score": float(complexity)
    }
