# tasks/task_builder.py
import random
import json

def build_task(task_id, reasoning_type="deduction", domain="math", cycle_id=None):
    # === Basic hardcoded bank for demo purposes ===
    triplet_bank = {
        "deduction": [
            {
                "program": "def f(x): return x * 3",
                "input": "4",
                "expected_output": "12"
            },
            {
                "program": "def f(x): return x[::-1]",
                "input": "'abc'",
                "expected_output": "'cba'"
            }
        ],
        "abduction": [
            {
                "program": "def f(x): return x + 2",
                "output": "9",
                "input": "7"  # correct input; will be inferred
            },
            {
                "program": "def f(x): return len(x)",
                "output": "5",
                "input": "'hello'"
            }
        ],
        "induction": [
            {
                "program": "def f(x): return x * x",
                "examples": [
                    {"i": "2", "o": "4"},
                    {"i": "3", "o": "9"},
                    {"i": "4", "o": "16"}
                ]
            }
        ]
    }

    # === Select a sample triplet ===
    sample = random.choice(triplet_bank[reasoning_type])

    # === Build base task ===
    task = {
        "task_id": task_id,
        "cycle_id": cycle_id,
        "reasoning_type": reasoning_type,
        "domain": domain,
        "program": sample["program"]
    }

    # === Attach data per reasoning type ===
    if reasoning_type == "deduction":
        task["input"] = sample["input"]
        task["expected_output"] = sample["expected_output"]
    elif reasoning_type == "abduction":
        task["output"] = sample["output"]
        task["input"] = sample["input"]  # hidden from solver; used for validation
    elif reasoning_type == "induction":
        task["examples"] = sample["examples"]

    return task
