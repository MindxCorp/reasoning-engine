# tasks/template_registry.py

from tasks.templates import (
    get_deduction_template,
    get_abduction_template,
    get_analogical_template,
    get_counterfactual_template,
    get_contrastive_template,
    get_teleological_template,
    get_philosophical_template
)

TEMPLATE_REGISTRY = {
    "deduction": get_deduction_template,
    "abduction": get_abduction_template,
    "analogical": get_analogical_template,
    "counterfactual": get_counterfactual_template,
    "contrastive": get_contrastive_template,
    "teleological": get_teleological_template,
    "philosophical_deduction": get_philosophical_template
}

def get_template_for_reasoning_type(reasoning_type: str):
    """
    Returns a reasoning template based on the reasoning type.
    """
    generator = TEMPLATE_REGISTRY.get(reasoning_type)
    if not generator:
        raise ValueError(f"No template found for reasoning_type: {reasoning_type}")
    return generator()
