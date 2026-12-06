# tasks/philosophical.py
"""
Programmatic Philosophical & Normative Deduction Task Generator.
Generates ethical, epistemological, and legal philosophy problems across 7 domains.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import PHILOSOPHICAL_BANKS, get_curriculum_bank_item


def generate_philosophical_deduction_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(PHILOSOPHICAL_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "premises": template["premises"],
        "question": template["question"],
        "domain": dom_key
    }

    return {
        "task_id": task_id,
        "reasoning_type": "philosophical_deduction",
        "reasoning_subtype": "normative_deduction",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Evaluate normative principles, deontological constraints, and epistemic consistency in {dom_key}.",
        "complexity_score": float(complexity)
    }
