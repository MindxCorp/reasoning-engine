import uuid
import random
import os
import importlib.util
from datetime import datetime

from db.connect import get_connection
from typing import cast, Dict, Any
from utils.trace_logger import log_trace
from utils.complexity_estimator import estimate_task_complexity
from utils.teacher_utils import get_target_complexity_range, insert_task_to_cycle
from utils.reasoning_type_resolver import resolve_generator_path
from utils.generator_builder import create_hybrid_generator
from utils.generator_manager import load_or_create_generator
from tasks.logic_rules import generate_logic_rules_task
from agents.curriculum_selector import (
    select_curriculum_focus,
    get_active_reasoning_types,
    get_active_domains
)
from llm.mind_interface import get_llm_config, generate_training_question

# === Generator imports ===
from tasks.task_generators import (
    generate_deduction_task,
    generate_abduction_task,
    generate_induction_task,
    generate_fuzzy_deduction_task,
    generate_counterfactual_task,
    generate_teleological_task,
    generate_analogical_task,
    generate_causal_induction_task,
    generate_contrastive_task
)
from tasks.philosophical import generate_philosophical_deduction_task
from tasks.hybrid.teleo_abduction import generate_teleo_abduction_task

GENERATOR_MAP = {
    "deduction": generate_deduction_task,
    "abduction": generate_abduction_task,
    "induction": generate_induction_task,
    "fuzzy_deduction": generate_fuzzy_deduction_task,
    "counterfactual": generate_counterfactual_task,
    "teleological": generate_teleological_task,
    "analogical": generate_analogical_task,
    "causal_induction": generate_causal_induction_task,
    "contrastive": generate_contrastive_task,
    "philosophical_deduction": generate_philosophical_deduction_task,
    "symbolic_logic": generate_logic_rules_task,
    "teleo-abduction": generate_teleo_abduction_task,
}


def ensure_reasoning_registered(reasoning_type, path):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT * FROM reasoning_types WHERE name = %s", (reasoning_type,))
        exists = cur.fetchone()

        if not exists:
            cur.execute("""
                INSERT INTO reasoning_types (name, description, prototype, active, created_at)
                VALUES (%s, %s, %s, 1, %s)
            """, (
                reasoning_type,
                f"Auto-registered type {reasoning_type}",
                '{}',
                datetime.now()
            ))
            print(f"[TeacherAgent] ✅ Registered reasoning_type: {reasoning_type}")

        cur.execute("SELECT * FROM generators WHERE name = %s", (reasoning_type,))
        gen_row = cur.fetchone()
        if not gen_row:
            cur.execute("""
                INSERT INTO generators (name, path, registered, created_at)
                VALUES (%s, %s, 1, %s)
            """, (
                reasoning_type,
                path,
                datetime.now()
            ))
            print(f"[TeacherAgent] ✅ Registered generator for: {reasoning_type}")

        conn.commit()


def run_teacher_cycle(cycle_id):
    # 1. Curriculum-guided or fallback selection
    focus = select_curriculum_focus(limit=1)
    if focus and isinstance(focus[0], dict):
        focus_row = cast(Dict[str, Any], focus[0])
        reasoning_type = focus_row.get("reasoning_type")
        domain = focus_row.get("domain")
    else:
        active_types = get_active_reasoning_types()
        active_domains = get_active_domains()

        if not active_types or not active_domains:
            print("[TeacherAgent] ❌ No active reasoning types or domains.")
            return None

        selected_type = random.choice(active_types)
        selected_type_cast = cast(Dict[str, Any], selected_type)
        reasoning_type = selected_type_cast.get("name")
        domain = random.choice(active_domains)

    # 2. Locate or create task generator
    generator = GENERATOR_MAP.get(cast(str, reasoning_type))
    if not generator:
        generator = load_or_create_generator(reasoning_type)
        if not generator:
            print(f"[TeacherAgent] ❌ Generator not available for {reasoning_type}")
            return None

    # 3. Create task with target complexity (Training AI synthesis vs. Curriculum Banks)
    min_cx, max_cx = get_target_complexity_range(reasoning_type, domain)
    task = None

    llm_cfg = get_llm_config()
    q_mode = (llm_cfg.get("training_question_mode") or "hybrid").lower()
    training_route = llm_cfg.get("resolved", {}).get("training", {})
    training_provider = training_route.get("provider", "ollama")

    # Keep symbolic_logic grounded in SymPy SAT generator; use Training AI LLM for open-domain synthesis
    use_ai_question = (
        reasoning_type != "symbolic_logic"
        and training_provider != "simulated"
        and (q_mode == "llm" or (q_mode == "hybrid" and random.random() < 0.5))
    )

    if use_ai_question:
        try:
            task = generate_training_question(str(reasoning_type), str(domain), complexity=int(max_cx))
            if task:
                print(
                    f"[TeacherAgent] 🤖 Synthesized {reasoning_type}::{domain} (cx={max_cx}) "
                    f"via Training AI ({task.get('generated_by')})"
                )
                log_trace(
                    "teacher_agent",
                    "ai_synthesis",
                    f"Synthesized {reasoning_type}::{domain} cx={max_cx} via {task.get('generated_by')}",
                    cycle_id,
                )
        except Exception as e:
            print(f"[TeacherAgent] ⚠️ AI question synthesis failed, falling back to bank: {e}")
            task = None

    if task is None:
        try:
            try:
                task = generator(domain, complexity=max_cx)
            except TypeError:
                task = generator(domain)
        except Exception as e:
            print(f"[TeacherAgent] ⚠️ Generator for {reasoning_type} failed: {e}")
            return None

    if not isinstance(task, dict) or all(
        key not in task for key in ["program", "premises", "input", "analogy", "observation"]
    ):
        print(f"[TeacherAgent] ⚠️ Unexpected task structure for {reasoning_type}::{domain}")
        return None

    # 4. Score and enrich
    if "complexity_score" not in task or not task["complexity_score"]:
        estimated_cx = estimate_task_complexity(task)
        task["complexity_score"] = max(min(estimated_cx, max_cx), min_cx)
    task["reasoning_type"] = reasoning_type
    task["domain"] = domain

    # 5. Save to DB
    return insert_task_to_cycle(task, cycle_id)


if __name__ == "__main__":
    run_teacher_cycle(cycle_id=str(uuid.uuid4()))
