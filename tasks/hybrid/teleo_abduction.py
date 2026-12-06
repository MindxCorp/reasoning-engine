# tasks/hybrid/teleo_abduction.py
"""
Programmatic Teleo-Abduction Task Generator.
Combines teleological goal-directed constraints with abductive inference across 7 domains.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import TELEO_ABDUCTION_BANKS, get_curriculum_bank_item


def generate_teleo_abduction_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(TELEO_ABDUCTION_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "goal": template["goal"],
        "observations": template["observations"],
        "question": template["question"],
        "domain": dom_key
    }

    return {
        "task_id": task_id,
        "reasoning_type": "teleo-abduction",
        "reasoning_subtype": "goal-driven_inference",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Combine abductive and teleological reasoning in {dom_key}: infer the most plausible action to achieve a specific goal.",
        "complexity_score": float(complexity)
    }
