# tasks/teleological.py
"""
Programmatic Teleological Reasoning Task Generator.
Generates goal-directed and functional purpose reasoning tasks across 7 curriculum domains.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import TELEOLOGICAL_BANKS, get_curriculum_bank_item


def generate_teleological_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(TELEOLOGICAL_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "structure": template["structure"],
        "question": template["question"],
        "domain": dom_key
    }

    return {
        "task_id": task_id,
        "reasoning_type": "teleological",
        "reasoning_subtype": "functional_purpose",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Use teleological reasoning to deduce the functional purpose and goal-directed utility of structures in the {dom_key} domain.",
        "complexity_score": float(complexity)
    }
