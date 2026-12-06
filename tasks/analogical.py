# tasks/analogical.py
"""
Programmatic Analogical Reasoning Task Generator.
Generates structural relational mappings across domains (Gentner Structure Mapping) for 7 domains.
"""

import uuid
from typing import Dict, Any
from tasks.curriculum_banks import ANALOGICAL_BANKS, get_curriculum_bank_item


def generate_analogical_task(domain: str = "general", complexity: int = 1) -> Dict[str, Any]:
    template = get_curriculum_bank_item(ANALOGICAL_BANKS, domain, complexity=complexity)
    dom_key = template["domain"]

    task_id = str(uuid.uuid4())
    input_data = {
        "analogy": template["analogy"],
        "question": template["question"],
        "domain": dom_key
    }

    return {
        "task_id": task_id,
        "reasoning_type": "analogical",
        "reasoning_subtype": "relational_mapping",
        "domain": dom_key,
        "program": None,
        "input": input_data,
        "expected_output": template["expected_output"],
        "examples": template.get("examples", []),
        "description": f"Identify the relational structure in the source system and map it to complete the analogy in {dom_key}.",
        "complexity_score": float(complexity)
    }
