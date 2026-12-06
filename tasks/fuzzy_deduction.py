# tasks/fuzzy_deduction.py
"""
Programmatic Fuzzy Deduction Task Generator.
Generates multi-rule soft reasoning problems with uncertainty, partial truths,
and confidence weightings across 7 curriculum domains.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import FUZZY_BANKS, get_curriculum_bank_item


def generate_fuzzy_deduction_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(FUZZY_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "observation": template["observation"],
        "question": template["question"],
        "available_rules": [r[0] for r in template["rules"]],
        "confidence_threshold": 0.80
    }

    return {
        "task_id": task_id,
        "reasoning_type": "fuzzy_deduction",
        "reasoning_subtype": "natural_confidence",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Apply fuzzy logic and probabilistic rule weights to select the most sound conclusion in the {dom_key} domain.",
        "complexity_score": float(complexity)
    }
