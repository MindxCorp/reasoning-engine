# scripts/validate_reasoning_templates.py
import sys
from pathlib import Path
root_dir = str(Path(__file__).resolve().parent.parent)
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from tasks.template_registry import TEMPLATE_REGISTRY

REQUIRED_KEYS = {"example_prompt", "logic_pattern", "input_structure", "domain_placeholders", "seed_question"}

def validate_template(name, template):
    errors = []

    if not isinstance(template, dict):
        return [f"❌ Template for '{name}' is not a dict. Got {type(template)} instead."]

    missing = REQUIRED_KEYS - template.keys()
    if missing:
        errors.append(f"❌ Template '{name}' missing keys: {missing}")

    if not isinstance(template.get("input_structure"), dict):
        errors.append(f"❌ input_structure in '{name}' should be a dict.")

    if not isinstance(template.get("domain_placeholders"), list):
        errors.append(f"❌ domain_placeholders in '{name}' should be a list.")

    return errors

def run_validation():
    print("🔍 Validating reasoning templates...\n")
    for name, get_template in TEMPLATE_REGISTRY.items():
        try:
            template = get_template()
            errors = validate_template(name, template)
            if errors:
                for err in errors:
                    print(err)
            else:
                print(f"✅ Template '{name}' is valid.")
        except Exception as e:
            print(f"❌ Exception while validating '{name}': {str(e)}")

if __name__ == "__main__":
    run_validation()
