# tasks/counterfactual.py
"""
Programmatic Counterfactual Task Generator.
Generates structural causal 'What-If' reasoning scenarios across 7 domains.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import COUNTERFACTUAL_BANKS, get_curriculum_bank_item


def generate_counterfactual_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(COUNTERFACTUAL_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "actual_scenario": template["actual_scenario"],
        "question": template["question"],
        "actual_output": template["actual_output"],
        "domain": dom_key
    }

    return {
        "task_id": task_id,
        "reasoning_type": "counterfactual",
        "reasoning_subtype": "what_if_intervention",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Evaluate how intervening on an antecedent condition alters the observed consequence in {dom_key}.",
        "complexity_score": float(complexity)
    }
