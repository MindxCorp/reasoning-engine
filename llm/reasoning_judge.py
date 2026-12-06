# llm/reasoning_judge.py

import re
from llm.mind_interface import query_llm
from utils.test_logic import test_solution


def baseline_test(task, student_output):
    return test_solution(task, student_output)


def judge_reasoning(task, student_output, use_llm_if_needed=True):
    result = baseline_test(task, student_output)
    if result["passed"] or not use_llm_if_needed:
        return result

    # Extract reasoning path cleanly for prompt
    reasoning_lines = student_output.get("reasoning_path", [])
    reasoning_text = "\n".join(reasoning_lines).strip()

    # === LLM Evaluation Fallback
    prompt = f"""
[Task Evaluation Request]

You are acting as a logical reasoning judge.
Evaluate the following task and determine if the student's answer and reasoning are valid, even if the format differs.

Task Description:
{task.get("description", "")}

Program:
{task.get("program", "")}

Input: {task.get("input", "")}
Expected Output: {task.get("expected_output", "")}

Student Answer:
{student_output.get("answer", "")}

Student Reasoning:
{reasoning_text}

Respond strictly with:
Answer: PASS or FAIL
Explanation: <your explanation>
"""

    judgment_task = {
        "reasoning_type": "evaluation",
        "student_output": student_output.get("answer", ""),
        "expected_output": task.get("expected_output", ""),
        "prompt_override": prompt.strip()
    }

    try:
        llm_result = query_llm("reasoning_judge", judgment_task)
        raw_ans = llm_result.get("answer", "").strip().lower()
        raw_text = str(llm_result.get("raw", ""))
        post_think = raw_text.split("</think>")[-1] if "</think>" in raw_text else raw_text
        explanation = "\n".join(llm_result.get("reasoning_path", [])).strip()

        # Robust verdict parsing
        is_pass = "pass" in raw_ans or bool(re.search(r'\b(answer:\s*pass|pass)\b', post_think, re.IGNORECASE))
        is_fail = "fail" in raw_ans or bool(re.search(r'\b(answer:\s*fail|fail)\b', post_think, re.IGNORECASE))

        passed = is_pass and not (is_fail and "pass" not in raw_ans)

        if passed:
            return {"passed": True, "reason": explanation, "hint": ""}
        else:
            return {"passed": False, "reason": explanation, "hint": "Review your logic and explanation."}

    except Exception as e:
        return {**result, "hint": f"LLM fallback failed: {str(e)}"}
