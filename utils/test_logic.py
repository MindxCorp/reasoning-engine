# utils/test_logic.py

import re
try:
    import Levenshtein
    def get_similarity(s1, s2):
        return Levenshtein.ratio(s1, s2)
except ImportError:
    import difflib
    def get_similarity(s1, s2):
        return difflib.SequenceMatcher(None, s1, s2).ratio()

from utils.reflection_logger import record_reflection
log = True  # Set to False to disable logging

def test_solution(task, student_output):
    program = task.get("program")
    reasoning_type = task.get("reasoning_type")
    expected_output = str(task.get("expected_output", "")).strip()
    student_answer = str(student_output.get("answer") or "").strip()

    raw_reasoning = student_output.get("reasoning_path")
    if isinstance(raw_reasoning, list):
        reasoning = "\n".join(raw_reasoning).lower()
    elif isinstance(raw_reasoning, str):
        reasoning = raw_reasoning.lower()
    else:
        reasoning = ""


    exp_lower = expected_output.lower().strip()
    ans_lower = student_answer.lower().strip()
    exp_clean = re.sub(r'[^\w\s]', '', exp_lower).strip()
    ans_clean = re.sub(r'[^\w\s]', '', ans_lower).strip()

    passed = (exp_lower == ans_lower) or (exp_clean == ans_clean)
    reason = f"Output mismatch: expected '{expected_output}', got '{student_answer}'"
    hint = ""
    similarity_score = 0.0

    # === ✅ Symbolic Logic Verification ===
    if reasoning_type == "symbolic_logic":
        expected_norm = expected_output.strip().upper()
        student_str = student_answer.strip().upper()
        is_valid_claim = "VALID" in student_str and "INVALID" not in student_str
        is_invalid_claim = "INVALID" in student_str

        if expected_norm == "VALID":
            passed = is_valid_claim
            if passed:
                reason = "Correctly deduced that the conclusion follows necessarily from premises (VALID)."
            else:
                reason = f"Argument is VALID, but student concluded '{student_answer}'."
                proof_steps = task.get("formal_proof", [])
                hint = "Review inference rules. Derivation: " + " -> ".join(proof_steps[-2:]) if proof_steps else "Check Modus Ponens or hypothetical syllogism."
        else:  # Expected INVALID
            passed = is_invalid_claim
            if passed:
                reason = "Correctly identified that the argument commits a formal fallacy (INVALID)."
            else:
                reason = f"Argument is INVALID (fallacy), but student concluded '{student_answer}'."
                counter_ex = task.get("counter_example")
                if counter_ex:
                    hint = f"Formal fallacy detected. Counter-example where premises hold but conclusion fails: {counter_ex}"
                else:
                    hint = "Look for fallacies like Affirming the Consequent or Denying the Antecedent."

    elif not passed:
        # 1. Semantic Token-set / Key concept overlap
        STOPWORDS = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'it', 'its', 'of', 'in', 'to',
            'for', 'and', 'or', 'on', 'at', 'by', 'from', 'this', 'that', 'with', 'as',
            'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'under', 'these'
        }
        exp_words = set(re.findall(r'\b\w+\b', exp_clean)) - STOPWORDS
        ans_words = set(re.findall(r'\b\w+\b', ans_clean)) - STOPWORDS
        if exp_words and len(exp_words.intersection(ans_words)) / len(exp_words) >= 0.70:
            exp_neg = any(w in exp_words for w in {'not', 'no', 'impermissible', 'cannot', 'never', 'invalid', 'false', 'fail'})
            ans_neg = any(w in ans_words for w in {'not', 'no', 'impermissible', 'cannot', 'never', 'invalid', 'false', 'fail'})
            if exp_neg == ans_neg:
                passed = True
                reason = f"Key concept match ({round(len(exp_words.intersection(ans_words)) / len(exp_words) * 100)}% concept overlap)"

        # 2. Polarity / Ethical conclusion alignment
        if not passed and (exp_lower.startswith("no") or exp_lower == "no"):
            if ans_lower.startswith("no") or "not " in ans_lower or "impermissible" in ans_lower:
                if "impermissible" in exp_lower and ("impermissible" in ans_lower or "not permissible" in ans_lower or "not morally permissible" in ans_lower):
                    passed = True
                    reason = "Polarity and conclusion match (impermissible)"
        elif not passed and (exp_lower.startswith("yes") or exp_lower == "yes"):
            if ans_lower.startswith("yes") or "permissible" in ans_lower:
                if "permissible" in exp_lower and "not permissible" not in ans_lower and "impermissible" not in ans_lower:
                    passed = True
                    reason = "Polarity and conclusion match (permissible)"

        # 3. String similarity and substring containment
        if not passed:
            similarity_score = get_similarity(exp_lower, ans_lower)
            if similarity_score > 0.75 or (len(expected_output) > 5 and exp_lower in ans_lower) or (len(student_answer) > 5 and ans_lower in exp_lower):
                passed = True
                reason = f"Close match (similarity score: {round(similarity_score, 2)})"

    # === ✅ Regex fallback check
    if not passed and reasoning_type != "symbolic_logic" and re.fullmatch(expected_output, student_answer, flags=re.IGNORECASE):
        passed = True
        reason = "Matched expected output via regex"

    # === ✅ Reasoning-specific hints
    if not passed:
        if reasoning_type == "deduction":
            if "loop" in reasoning or "range" in reasoning:
                hint = "Check off-by-one errors in your loop range."
            elif program and "+" in str(program) and "-" in reasoning:
                hint = "You may have misinterpreted the function's operation."
        elif reasoning_type == "abduction":
            if "reverse" in reasoning or "invert" in reasoning:
                hint = "Try reasoning backwards from the output to the input."
        elif reasoning_type == "induction":
            if "pattern" not in reasoning:
                hint = "Look for a consistent transformation pattern from input to output."
        elif reasoning_type == "counterfactual":
            if "if" not in reasoning and "would have" not in reasoning:
                hint = "Try reasoning about what *would have happened* if conditions were different."
        elif reasoning_type == "teleological":
            if "goal" not in reasoning:
                hint = "Think about which action best serves the intended goal."
        elif reasoning_type == "analogical":
            if "like" not in reasoning and "similar to" not in reasoning:
                hint = "Try mapping the relationship between two similar concepts."
        elif reasoning_type == "contrastive":
            if "difference" not in reasoning and "contrast" not in reasoning:
                hint = "Look for a key difference that explains the outcome."
        elif reasoning_type == "causal_induction":
            if "because" not in reasoning and "led to" not in reasoning:
                hint = "Try identifying the underlying cause behind the pattern."
        elif reasoning_type == "fuzzy_deduction":
            if "likely" not in reasoning and "probably" not in reasoning:
                hint = "Use soft logic — some answers are more plausible than others, not absolute."
        elif reasoning_type == "philosophical_deduction":
            if "therefore" not in reasoning and "logically follows" not in reasoning:
                hint = "Use structured logic from abstract premises to reach your conclusion."

    # === ✅ Symbolic reasoning quality check
    reasoning_quality = sum([
        bool(re.search(r"\bbecause\b", reasoning)),
        bool(re.search(r"\btherefore\b", reasoning)),
        bool(re.search(r"\bso\b", reasoning)),
        bool(re.search(r"\bthus\b", reasoning))
    ])

    reasoning_feedback = f"Reasoning quality markers: {reasoning_quality}/4"

    if log and "task_id" in task and "cycle_id" in task:
        reflection_text = f"Test result: {'pass' if passed else 'fail'}.\n"
        reflection_text += f"Hint: {hint}\n"
        reflection_text += f"{reasoning_feedback}"

        record_reflection(
            cycle_id=task["cycle_id"],
            agent_name="tester_agent",
            reflection=reflection_text,
            category="evaluation_feedback",
            reasoning_type=task.get("reasoning_type"),
            domain=task.get("domain"),
            importance=reasoning_quality  # using as a proxy score
        )

    return {
        "passed": passed,
        "reason": reason,
        "hint": hint,
        "similarity_score": round(similarity_score, 2),
        "reasoning_quality_score": reasoning_quality,
        "reasoning_feedback": reasoning_feedback
    }
