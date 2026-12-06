# tasks/induction.py
"""
Programmatic Induction Task Generator.
Generates empirical pattern generalization across 7 curriculum domains.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import INDUCTION_BANKS, get_curriculum_bank_item


def generate_induction_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(INDUCTION_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "observations": template["observations"],
        "question": template["question"],
        "domain": dom_key
    }

    return {
        "task_id": task_id,
        "reasoning_type": "induction",
        "reasoning_subtype": "pattern_generalization",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Induce a general universal rule or invariant from recurring observations in the {dom_key} domain.",
        "complexity_score": float(complexity)
    }
