# cycle_manager.py

import uuid
import datetime
from db.connect import get_connection
from agents import teacher_agent, student_agent, tester_agent, planner_agent, reflective_agent, principal_agent
from utils.trace_logger import log_trace
from utils.state_tracker import get_current_state, update_state, get_latest_cycle_id
from utils.state_healer import heal_system_state
from typing import cast, Dict, Any


AGENT_SEQUENCE = [
    "teacher_agent",
    "student_agent",
    "tester_agent",
    "planner_agent",
    "reflective_agent",
    "principal_agent"
]

def get_state():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT * FROM system_state WHERE id = 1")
        return cur.fetchone()


def reset_state():
    update_state(str(uuid.uuid4()), None, "teacher_agent")

def is_task_resolved(cycle_id):
    raw_state = get_current_state(cycle_id)
    state = cast(Dict[str, Any], raw_state)
    return state.get("current_task_mode") in ["success", "failure"]

def run_next_agent():
    heal_system_state()   
    raw_state = get_current_state()
    if raw_state is None:
        print("[CycleManager] ❌ get_current_state() returned None.")
        return

    state = cast(Dict[str, Any], raw_state)

    # Ensure it's treated as a dictionary explicitly
    agent = state["next_agent"]
    task_id = state["current_task_id"]
    mode = state["current_task_mode"]
    cycle_id = state["current_cycle_id"]


    if not agent:
        log_trace("cycle_manager", "error", "❌ Missing next_agent in state", state.get("current_cycle_id"))
        return

    if agent in ["student_agent", "tester_agent"] and not task_id:
        log_trace("cycle_manager", "error", f"❌ Agent {agent} requires task_id but none found", cycle_id)
        update_state(cycle_id, None, "teacher_agent", mode=None)
        return

    if agent == "tester_agent" and mode not in ["running", "success", "failure", "evaluating"]:
        log_trace("cycle_manager", "warn", "⚠️ Tester ran without running task mode", cycle_id)


    if not cycle_id:
        print("[CycleManager] ❌ No valid cycle_id. System may be healing.")
        return

    # 🎯 TEACHER runs when starting fresh or previous task was resolved
    if agent == "teacher_agent":
        if mode not in ["success", "failure", "idle", None]:
            log_trace("cycle_manager", "halt", "⏸️ Waiting for task resolution", cycle_id)
            return

        task = teacher_agent.run_teacher_cycle(cycle_id)
        if task:
            update_state(
                cycle_id=cycle_id,
                task_id=task["task_id"],
                next_agent="student_agent",
                mode="running"
            )
        else:
            log_trace("cycle_manager", "warn", f"⚠️ Teacher did not return a task for cycle {state['current_cycle_id']}")
            update_state(
                cycle_id=cycle_id,
                task_id=None,
                next_agent="teacher_agent",
                mode="idle"
            )

    # 🎯 STUDENT only runs when task is running
    elif agent == "student_agent":
        if mode != "running":
            log_trace("cycle_manager", "halt", "⏸️ No active task for student", cycle_id)
            return
        student_agent.run_student_cycle(cycle_id)

    # 🎯 TESTER always follows student, evaluates and sets result
    elif agent == "tester_agent":
        tester_agent.run_tester_cycle(cycle_id)

    # 🎯 REFLECTIVE analyzes complexity trends and evolution
    elif agent == "reflective_agent":
        reflective_agent.run_reflection_cycle(cycle_id)
        update_state(
            cycle_id=cycle_id,
            task_id=task_id,
            next_agent="planner_agent",
            mode=mode
        )

    # 🎯 PLANNER assesses failure clusters and mutations
    elif agent == "planner_agent":
        planner_agent.run_planner_cycle(cycle_id)
        update_state(
            cycle_id=cycle_id,
            task_id=task_id,
            next_agent="principal_agent",
            mode=mode
        )

    # 🎯 PRINCIPAL adjusts curriculum bands and starts next cycle
    elif agent == "principal_agent":
        principal_agent.run_principal_cycle(cycle_id)

        # 🧬 Recursive Evolution & Distillation Check
        try:
            from evolution.model_evolver import check_and_evolve_generation
            evo_res = check_and_evolve_generation(batch_threshold=3)
            if evo_res.get("evolved"):
                log_trace("cycle_manager", "model_evolution", f"🚀 Promoted to {evo_res.get('generation')}", cycle_id)
        except Exception as e:
            log_trace("cycle_manager", "warn", f"Evolution check failed: {e}", cycle_id)

        next_cycle_id = str(uuid.uuid4())
        update_state(
            cycle_id=next_cycle_id,
            task_id=None,
            next_agent="teacher_agent",
            mode="idle"
        )

if __name__ == "__main__":
    run_next_agent()
