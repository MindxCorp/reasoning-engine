# tasks/abduction.py
"""
Programmatic Abduction Task Generator.
Generates complex Inference to the Best Explanation (IBE) problems across 7 domains.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import ABDUCTION_BANKS, get_curriculum_bank_item


def generate_abduction_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(ABDUCTION_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "observation": template["observation"],
        "known_facts": template["known_facts"],
        "question": template["question"],
        "domain": dom_key
    }

    return {
        "task_id": task_id,
        "reasoning_type": "abduction",
        "reasoning_subtype": "best_explanation",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Use abductive reasoning (inference to the best explanation) in the {dom_key} domain.",
        "complexity_score": float(complexity)
    }
