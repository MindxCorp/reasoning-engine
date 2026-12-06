# utils/example_injector.py

from utils.example_generator import generate_synthetic_examples
from memory.evolutionary_memory import get_evolved_exemplars
import random

def ensure_examples(task):
    if "examples" in task and task["examples"]:
        return task  # Already has examples

    reasoning_type = task.get("reasoning_type", "").lower()
    domain = task.get("domain", "general")

    # 1. 🧬 Try retrieving evolved gold exemplars from memory bank
    evolved = get_evolved_exemplars(reasoning_type, domain, max_count=2)
    if evolved:
        task["examples"] = evolved
        task["example_source"] = "evolutionary_memory"
        return task

    # 2. Fallback to baseline synthetic examples
    input_val = task.get("input", 1)
    expected_output = task.get("expected_output", 1)

    examples = []

    if reasoning_type == "deduction":
        examples = [{"input": 2, "output": 5}, {"input": 4, "output": 7}]
    elif reasoning_type == "abduction":
        examples = [{"input": 3, "output": 6}, {"input": 4, "output": 8}]
    elif reasoning_type == "induction":
        examples = [{"input": 1, "output": 1}, {"input": 2, "output": 4}, {"input": 3, "output": 9}]
    elif reasoning_type == "analogical":
        examples = [{"input": "'The cat runs'", "output": "'The dog runs'"}, {"input": "'A cat sleeps'", "output": "'A dog sleeps'"}]
    elif reasoning_type == "counterfactual":
        examples = [{"input": 5, "output": 3}, {"input": 6, "output": 4}]
    elif reasoning_type == "causal_induction":
        examples = [{"input": 1, "output": 3}, {"input": 2, "output": 5}, {"input": 3, "output": 7}]
    elif reasoning_type == "teleological":
        examples = [{"input": 8, "output": 9}, {"input": 9, "output": 10}]
    elif reasoning_type == "fuzzy_deduction":
        examples = [{"input": 18, "output": "low"}, {"input": 25, "output": "medium"}, {"input": 32, "output": "high"}]
    elif reasoning_type == "philosophical_deduction":
        examples = [{
            "premises": ["All humans are mortal.", "Socrates is a human."],
            "question": "Is Socrates mortal?",
            "answer": "Yes, because he is a human and all humans are mortal."
        }]
    else:
        examples = [{"input": input_val, "output": expected_output}]

    task["examples"] = examples
    task["example_generated"] = True
    return task
