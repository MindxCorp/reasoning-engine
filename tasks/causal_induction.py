# tasks/causal_induction.py
"""
Programmatic Causal Induction Task Generator.
Generates multi-example cause-effect patterns across 7 domains with variable complexity.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import CAUSAL_BANKS, get_curriculum_bank_item


def generate_causal_induction_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(CAUSAL_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "observation": template["observation"],
        "question": template["question"],
        "causal_domain": dom_key,
        "complexity_tier": complexity
    }

    return {
        "task_id": task_id,
        "reasoning_type": "causal_induction",
        "reasoning_subtype": "semantic_cause_effect",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Observe causal patterns in the {dom_key} domain. Infer the most rigorous root cause behind the observed phenomenon.",
        "complexity_score": float(complexity)
    }
