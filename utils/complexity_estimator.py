# utils/complexity_estimator.py

import ast

def estimate_program_complexity(program_code):
    try:
        tree = ast.parse(program_code)
    except Exception:
        return 10  # fallback: assume max complexity for invalid/messy code

    features = {
        "branches": 0,
        "loops": 0,
        "calls": 0,
        "depth": 0
    }

    def walk(node, depth=0):
        features["depth"] = max(features["depth"], depth)

        if isinstance(node, (ast.If, ast.IfExp)):
            features["branches"] += 1
        elif isinstance(node, (ast.For, ast.While)):
            features["loops"] += 1
        elif isinstance(node, ast.Call):
            features["calls"] += 1

        for child in ast.iter_child_nodes(node):
            walk(child, depth + 1)

    walk(tree)

    score = (
        1 * features["branches"] +
        2 * features["loops"] +
        1 * features["calls"] +
        1 * features["depth"]
    )

    # Clamp score to 1–10
    return max(1, min(score, 10))

def estimate_task_complexity(task):
    base = 1

    if task.get("reasoning_type") == "induction":
        base += 2
    elif task.get("reasoning_type") == "abduction":
        base += 1
    elif task.get("reasoning_type") == "counterfactual":
        base += 2

    program_score = estimate_program_complexity(task.get("program", ""))
    complexity = base + program_score

    return min(complexity, 10)
