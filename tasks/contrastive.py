# tasks/contrastive.py
"""
Programmatic Contrastive Reasoning Task Generator.
Generates differential analysis problems based on Mill's Method of Difference across 7 domains.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import CONTRASTIVE_BANKS, get_curriculum_bank_item


def generate_contrastive_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(CONTRASTIVE_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "scenario": template["scenario"],
        "question": template["question"],
        "domain": dom_key
    }

    return {
        "task_id": task_id,
        "reasoning_type": "contrastive",
        "reasoning_subtype": "differential_analysis",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Use contrastive reasoning to isolate the critical determining factor differentiating outcomes in {dom_key}.",
        "complexity_score": float(complexity)
    }
