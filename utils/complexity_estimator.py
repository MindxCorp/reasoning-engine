# utils/complexity_estimator.py

import ast
import json


def estimate_program_complexity(program_code):
    if not program_code or not isinstance(program_code, str) or not program_code.strip():
        return 0

    try:
        tree = ast.parse(program_code)
    except Exception:
        return 5  # moderate fallback for unparseable code snippets

    features = {
        "branches": 0,
        "loops": 0,
        "calls": 0,
        "depth": 0,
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
        1 * features["branches"]
        + 2 * features["loops"]
        + 1 * features["calls"]
        + 1 * features["depth"]
    )

    return max(1, min(score, 10))


def _estimate_reasoning_structure_complexity(task) -> int:
    """
    Estimates complexity (1–10) for non-code reasoning tasks based on explicit
    curriculum tier, premise/observation count, symbolic operators, and prompt depth.
    """
    inp = task.get("input")
    if isinstance(inp, str):
        try:
            inp = json.loads(inp)
        except Exception:
            inp = {"text": inp}
    if not isinstance(inp, dict):
        inp = {}

    # 1. Respect explicit calibrated complexity_tier if present
    tier = inp.get("complexity_tier")
    if isinstance(tier, (int, float)) and 1 <= int(round(tier)) <= 10:
        return int(round(tier))

    # 2. Structural heuristic for tasks without an explicit tier
    score = 1
    rtype = str(task.get("reasoning_type") or "").lower()
    if rtype in ("counterfactual", "teleo-abduction", "contrastive"):
        score += 1

    premises = inp.get("premises") or inp.get("premises_symbolic") or inp.get("observations")
    if isinstance(premises, list):
        # 2 premises -> +0, 3-4 -> +1, 5+ -> +2..3
        score += min(4, max(0, len(premises) - 2))

    # Count textual richness (multi-clause / distractor length)
    text_parts = []
    for k in ("observation", "question", "actual_scenario", "structure", "conclusion", "text"):
        v = inp.get(k)
        if isinstance(v, str) and v.strip():
            text_parts.append(v.strip())
    combined = " ".join(text_parts)
    word_count = len(combined.split())
    if word_count >= 100:
        score += 3
    elif word_count >= 60:
        score += 2
    elif word_count >= 35:
        score += 1

    # Symbolic connective density
    sym_blob = " ".join(inp.get("premises_symbolic", [])) + " " + str(inp.get("conclusion_symbolic", ""))
    op_hits = sum(sym_blob.count(op) for op in ("->", "⊃", "&", "•", "|", "∨", "~", "↔", "≡"))
    if op_hits >= 5:
        score += 2
    elif op_hits >= 3:
        score += 1

    return max(1, min(score, 10))


def estimate_task_complexity(task):
    if not isinstance(task, dict):
        return 1

    # If the Teacher/Curriculum already assigned a calibrated complexity_score (1..10), preserve it
    existing = task.get("complexity_score")
    if isinstance(existing, (int, float)) and 1 <= existing <= 10:
        return int(round(existing))

    program = task.get("program")
    if isinstance(program, str) and program.strip():
        base = 1
        if task.get("reasoning_type") == "induction":
            base += 2
        elif task.get("reasoning_type") == "abduction":
            base += 1
        elif task.get("reasoning_type") == "counterfactual":
            base += 2
        program_score = estimate_program_complexity(program)
        return max(1, min(base + program_score, 10))

    return _estimate_reasoning_structure_complexity(task)
