# agents/question_builder_agent.py

import uuid
from typing import Dict, Any
from utils.type_utils import ensure_dict_recursive

def build_question(reasoning_type: str, domain: str, template: Dict[str, Any]) -> Dict[str, Any]:
    """
    Builds a semantically rich reasoning task from the template for the given reasoning_type and domain.
    """

    domain_concepts = get_domain_concepts(domain)
    input_data = inject_semantic_values(
        input_structure=template.get("input_structure", {}),
        placeholders=template.get("domain_placeholders", []),
        concepts=domain_concepts
    )

    # Construct semantic prompt
    example = template.get("example_prompt", "")
    pattern = template.get("logic_pattern", "")
    question = template.get("seed_question", f"What follows from this {pattern} reasoning?")

    prompt = (
        f"{example}\n"
        f"In the context of {domain}, use {pattern} to answer:\n\n"
        f"{question}"
    )

    task = {
        "task_id": str(uuid.uuid4()),
        "cycle_id": None,
        "reasoning_type": reasoning_type,
        "domain": domain,
        "question": prompt,
        "input": input_data,
        "expected_output": generate_expected_output(input_data),
        "template_used": pattern
    }

    return ensure_dict_recursive(task)

def inject_semantic_values(input_structure: Dict[str, Any], placeholders: list, concepts: Dict[str, str]) -> Dict[str, Any]:
    def recursive_replace(value):
        if isinstance(value, str):
            for ph in placeholders:
                if ph in concepts:
                    value = value.replace(ph, concepts[ph])
        elif isinstance(value, list):
            return [recursive_replace(v) for v in value]
        elif isinstance(value, dict):
            return {k: recursive_replace(v) for k, v in value.items()}
        return value

    result = recursive_replace(input_structure)

    if not isinstance(result, dict):
        raise TypeError(f"Expected input_structure to resolve to Dict[str, Any], got {type(result).__name__}")

    return result


def get_domain_concepts(domain: str) -> Dict[str, str]:
    return {
        "physics": {
            "X": "forces", "Y": "acceleration", "Z": "gravity"
        },
        "ethics": {
            "X": "morally good actions", "Y": "promote autonomy", "Z": "telling the truth"
        },
        "logic": {
            "X": "valid arguments", "Y": "lead to true conclusions", "Z": "modus ponens"
        },
        "financial": {
            "X": "interest rates", "Y": "investment behavior", "Z": "stock market performance"
        },
        "biology": {
            "X": "adaptations", "Y": "survival advantage", "Z": "camouflage"
        }
    }.get(domain, {
        "X": "concepts", "Y": "effects", "Z": "example"
    })

def generate_expected_output(input_data: Dict[str, Any]) -> str:
    if "premises" in input_data:
        return "Yes, the conclusion follows from the premises."
    if "question" in input_data:
        return f"Answer to: {input_data['question']}"
    return "Answer generated based on reasoning."
