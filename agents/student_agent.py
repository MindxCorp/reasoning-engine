# agents/student_agent.py

import json
import time
from typing import cast, Dict, Any

from db.connect import get_connection
from llm.mind_interface import query_llm
from utils.trace_logger import log_trace
from utils.test_logic import test_solution
from utils.state_tracker import get_current_state, update_state
from utils.example_injector import ensure_examples
from utils.get_last_hint import get_last_hint
from utils.complexity_estimator import estimate_task_complexity

from tasks.tasks import (
    get_task_by_id,
    set_final_result,
    increment_retry_count,
    set_status,
    log_student_attempt,
    update_task_with_student_output
)

RETRY_LIMIT = 3

def normalize_answer(answer):
    return str(answer).strip().strip('"').lower()

def run_student_cycle(cycle_id):
    raw_state = get_current_state()
    if raw_state is None:
        print("[StudentAgent] ❌ No system state available.")
        return

    state = cast(Dict[str, Any], raw_state)
    task_id = state.get("current_task_id")
    if not task_id:
        log_trace("student_agent", "halt", "🛑 No task_id set in system_state", cycle_id)
        return

    task = get_task_by_id(task_id)
    if not task:
        log_trace("student_agent", "halt", f"🛑 Task {task_id} missing from DB", cycle_id)
        update_state(cycle_id, None, "teacher_agent", mode=None)
        return

    retry_count = task.get("retry_count", 0)
    print(f"[student_agent | start] Attempting task {task_id} (retry #{retry_count})")
    log_trace("student_agent", "start", f"Attempting task {task_id}", cycle_id)

    try:
        # Defensive parsing of examples
        if isinstance(task.get("examples"), str):
            try:
                task["examples"] = json.loads(task["examples"])
            except Exception as e:
                log_trace("student_agent", "error", f"❌ Failed to parse examples: {str(e)}", cycle_id)
                task["examples"] = []

        if not isinstance(task.get("reasoning_path"), list):
            task["reasoning_path"] = []

        # Inject synthetic examples if needed
        task = ensure_examples(task)
        if task.get("example_generated"):
            log_trace("student_agent", "info", f"🧪 Synthetic examples generated for task {task_id}", cycle_id)

        print(f"[DEBUG] task type: {type(task)}, content: {repr(task)[:300]}")
        print("[DEBUG] Parsed examples:", task.get("examples"))

        # Inject hint if retrying
        if retry_count > 0:
            last_hint = get_last_hint(task_id)
            if last_hint:
                task["description"] = f"{task.get('description', '')}\n\nHint: {last_hint}"

        result = query_llm(role="student", task=task)

    except Exception as e:
        log_trace("student_agent", "error", f"❌ LLM query failed: {str(e)}", cycle_id)
        time.sleep(2)
        return

    answer = normalize_answer(result.get("answer", ""))
    reasoning_path = result.get("reasoning_path", []) or ["No reasoning steps provided by LLM."]

    update_task_with_student_output(task_id, answer, reasoning_path)

    log_trace("student_agent", "raw_reply", result.get("raw", ""), cycle_id)
    log_trace("student_agent", "reasoning", "\n".join(reasoning_path), cycle_id)
    log_trace("student_agent", "answer", answer, cycle_id)

    if answer in {"", "unknown", "error"}:
        log_trace("student_agent", "error", f"❌ Invalid answer: '{answer}'", cycle_id)

    # Preserve calibrated Teacher complexity score (only estimate if missing/unset)
    task["student_output"] = answer
    task["student_reasoning"] = reasoning_path
    existing_cx = task.get("complexity_score")
    if not isinstance(existing_cx, (int, float)) or existing_cx < 1 or existing_cx > 10:
        task["complexity_score"] = estimate_task_complexity(task)
    else:
        task["complexity_score"] = int(round(existing_cx))
    log_trace(
        "student_agent",
        "complexity",
        f"Task complexity: {task['complexity_score']}/10 ({task.get('reasoning_type')}::{task.get('domain')})",
        cycle_id,
    )

    # Preliminary baseline verification
    test_results = test_solution(task, result)
    preliminary_passed = test_results.get("passed", False)

    # Set task state for TesterAgent verification
    set_status(task_id, "student_attempted")
    update_state(cycle_id, task_id, "tester_agent", mode="running")

    # Record initial attempt; tester_agent will update outcome after formal verification
    log_student_attempt(
        task_id=task_id,
        cycle_id=cycle_id,
        agent_name="student_agent",
        reasoning_type=task.get("reasoning_type"),
        domain=task.get("domain"),
        answer=answer,
        reasoning_path=reasoning_path,
        passed=preliminary_passed,
        attempt_number=retry_count + 1
    )


if __name__ == "__main__":
    import uuid
    run_student_cycle(cycle_id=str(uuid.uuid4()))
