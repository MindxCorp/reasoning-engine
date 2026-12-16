# agents/tester_agent.py

import json
from typing import cast, Dict, Any
from tasks.tasks import (
    get_task_by_id,
    set_final_result,
    increment_retry_count,
    refresh_task_by_id,
    log_tester_result,
    update_student_attempt_outcome
)
from utils.state_tracker import get_current_state, update_state
from utils.trace_logger import log_trace
from llm.reasoning_judge import judge_reasoning
from utils.reflection_logger import record_reflection
from memory.reasoning_evolution import record_reasoning_evolution, record_task_performance

RETRY_LIMIT = 3


def run_tester_cycle(cycle_id):
    raw_state = get_current_state()
    if raw_state is None:
        print("[TesterAgent] ❌ No system state available.")
        return
    
    state = cast(Dict[str, Any], raw_state)  # ✅ Tells Pyright: "this is a dict"
    task_id = state.get("current_task_id")

    if not task_id:
        log_trace("tester_agent", "halt", "🛑 No task_id set in system_state — cannot proceed.", cycle_id)
        print("[TesterAgent] 🛑 No current task assigned. Halting.")
        return

    task = refresh_task_by_id(task_id)

    if not task:
        log_trace("tester_agent", "halt", f"🛑 Task {task_id} not found in DB. Resetting state.", cycle_id)
        update_state(cycle_id, None, "teacher_agent", mode=None)
        return

    task = cast(Dict[str, Any], refresh_task_by_id(task_id))
    print("[TesterAgent] DEBUG - Task student_output:", task.get("student_output"))
    print("[TesterAgent] DEBUG - Task student_reasoning:", task.get("student_reasoning"))

    retry_count = task.get("retry_count", 0)


    log_trace("tester_agent", "start", f"🧪 Testing task {task_id}", cycle_id)

    student_output = {
        "answer": task.get("student_output", "").strip(),
        "reasoning_path": task.get("student_reasoning", "").split("\n")
    }

    try:
        result = judge_reasoning(task, student_output, use_llm_if_needed=True)
    except Exception as e:
        log_trace("tester_agent", "error", f"❌ Judge failed: {str(e)}", cycle_id)
        return

    passed = result.get("passed", False)
    reason = result.get("reason", "No reason provided.")

    # Enhanced hint: use judge explanation
    hint = result.get("explanation") or result.get("hint") or "Review your logic and explanation."


    if passed:
        set_final_result(task_id, "pass")
        update_student_attempt_outcome(task_id, retry_count + 1, True)
        log_tester_result(
            task_id=task_id,
            cycle_id=cycle_id,
            attempt_number=retry_count + 1,
            test_result="pass",
            hint_text="",
            final_outcome="pass"
        )
        log_trace("tester_agent", "result", "✅ Confirmed pass", cycle_id)
        record_task_performance(task, passed=True, cycle_id=cycle_id)
        update_state(cycle_id, task_id, "reflective_agent", mode="success")
    else:
        update_student_attempt_outcome(task_id, retry_count + 1, False)
        log_trace("tester_agent", "result", f"❌ Confirmed fail: {reason}", cycle_id)
        if hint:
            log_trace("tester_agent", "hint", hint, cycle_id)

        record_reflection(
            cycle_id=cycle_id,
            task_id=task_id,
            agent_name="tester_agent",
            reflection=f"Test result: {'pass' if passed else 'fail'}.\nHint: {hint}\nReason: {reason}",
            category="evaluation_feedback",
            reasoning_type=task.get("reasoning_type"),
            domain=task.get("domain"),
            importance=result.get("reasoning_quality_score", 0)
        )

        if retry_count + 1 >= RETRY_LIMIT:
            set_final_result(task_id, "retry_limit")
            log_tester_result(
                task_id=task_id,
                cycle_id=cycle_id,
                attempt_number=retry_count + 1,
                test_result="fail",
                hint_text=hint,
                final_outcome="retry_limit"
            )
            log_trace("tester_agent", "status", "🛑 Retry limit reached — final fail.", cycle_id)
            record_task_performance(task, passed=False, cycle_id=cycle_id)
            update_state(cycle_id, task_id, "reflective_agent", mode="failure")
        else:
            increment_retry_count(task_id)
            log_tester_result(
                task_id=task_id,
                cycle_id=cycle_id,
                attempt_number=retry_count + 1,
                test_result="fail",
                hint_text=hint,
                final_outcome="retry"
            )
            update_state(cycle_id, task_id, "student_agent", mode="running")
            log_trace("tester_agent", "status", f"🔁 Returned to student for retry #{retry_count + 2}", cycle_id)

    # Evolution tracking for symbolic learning
    record_reasoning_evolution(
        cycle_id=cycle_id,
        reasoning_type=task.get("reasoning_type"),
        domain=task.get("domain"),
        complexity_score=task.get("complexity_score"),
        passed=passed,
        agent_name="tester_agent"
    )

    
