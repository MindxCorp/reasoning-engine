# agents/reflective_agent.py

import os
import json
import datetime
import uuid
from db.connect import get_connection
from typing import cast, Dict, Any
from utils.trace_logger import log_trace
from utils.reflection_logger import record_reflection
from utils.state_tracker import get_current_state
from memory.reasoning_evolution import record_reasoning_evolution


LOG_DIR = "logs/tool_tests"
MAX_LOGS = 5

def analyze_complexity_trends(cycle_id=None):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT reasoning_type, domain, complexity_score,
                   COUNT(*) as total,
                   SUM(success) as correct,
                   (SUM(success) / COUNT(*)) AS accuracy
            FROM task_performance
            GROUP BY reasoning_type, domain, complexity_score
            ORDER BY reasoning_type, domain, complexity_score
        """)
        rows = cur.fetchall()

    drop_offs = []

    for (rtype, domain), group in group_by_reasoning(rows):
        previous_accuracy = None
        for cx in sorted(group.keys()):
            acc = group[cx]["accuracy"]
            if previous_accuracy is not None and acc < previous_accuracy - 0.25:
                msg = (f"⚠️ Accuracy drop for {rtype}::{domain} from "
                       f"{previous_accuracy:.1%} → {acc:.1%} at complexity {cx}")
                drop_offs.append((rtype, domain, cx))
                log_trace("reflective_agent", "complexity_drop", msg, cycle_id)

                # ✅ New: record for reflection dataset
                record_reflection(
                    cycle_id=cycle_id,
                    agent_name="reflective_agent",
                    reasoning_type=rtype,
                    domain=domain,
                    reflection=msg,
                    category="complexity_trend",
                    importance=1.0
                )
            previous_accuracy = acc

    return drop_offs


def group_by_reasoning(rows):
    grouped = {}
    for row in rows:
        key = (row["reasoning_type"], row["domain"])
        cx = row["complexity_score"]
        if key not in grouped:
            grouped[key] = {}
        grouped[key][cx] = {
            "accuracy": row["accuracy"],
            "total": row["total"],
            "correct": row["correct"]
        }
    return grouped


def load_recent_logs(limit=MAX_LOGS):
    logs = []
    
    if not os.path.exists(LOG_DIR):
        print(f"[ReflectiveAgent] ⚠️ Log directory missing: {LOG_DIR}")
        return []

    all_files = sorted(
        [f for f in os.listdir(LOG_DIR) if f.endswith(".json")],
        reverse=True
    )[:limit]

    for filename in all_files:
        with open(os.path.join(LOG_DIR, filename)) as f:
            try:
                logs.extend(json.load(f))
            except Exception:
                continue
    return logs



def aggregate_success_rates(logs):
    stats = {}
    for entry in logs:
        name = entry["tool_name"]
        if name not in stats:
            stats[name] = {"total": 0, "success": 0}
        stats[name]["total"] += 1
        if "error" not in entry:
            stats[name]["success"] += 1

    reflections = []
    for name, data in stats.items():
        rate = data["success"] / data["total"]
        if rate < 0.5:
            action = "consider_disabling"
        elif rate < 0.8:
            action = "flag_for_review"
        else:
            action = "performing_well"

        reflections.append({
            "tool_name": name,
            "success_rate": round(rate, 3),
            "action": action
        })
    return reflections


def insert_reflections(reflections):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        for r in reflections:
            cur.execute("""
                INSERT INTO tool_reflections (tool_name, success_rate, action)
                VALUES (%s, %s, %s)
            """, (r["tool_name"], r["success_rate"], r["action"]))
        conn.commit()


def auto_disable_failing_tools(reflections):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        for r in reflections:
            if r["action"] == "consider_disabling":
                cur.execute("UPDATE tool_registry SET active = 0 WHERE name = %s", (r["tool_name"],))
        conn.commit()


def record_reflection(cycle_id, agent_name, reflection, category=None, reasoning_type=None, domain=None, importance=0.0):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO reflection_log (
                cycle_id, agent_name, reflection, category,
                reasoning_type, domain, importance_score
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            cycle_id, agent_name, reflection, category,
            reasoning_type, domain, importance
        ))
        conn.commit()        


def run_reflection_cycle(cycle_id):
    if not cycle_id:
        print("[ReflectiveAgent] 🛑 No cycle_id provided. Cannot run reflection.")
        return

    state = get_current_state(cycle_id)
    if not state:
        log_trace("reflective_agent", "halt", f"🛑 No system state found for cycle {cycle_id}.", cycle_id)
        return

    logs = load_recent_logs()
    if logs:
        reflections = aggregate_success_rates(logs)
        insert_reflections(reflections)
        auto_disable_failing_tools(reflections)
        for r in reflections:
            print(f"[ReflectiveAgent] {r['tool_name']}: {r['success_rate']*100:.1f}% → {r['action']}")
            log_trace("reflective_agent", "tool_evaluation", f"{r['tool_name']} → {r['action']}", cycle_id)
    else:
        print("[ReflectiveAgent] ℹ️ No recent tool test logs; evaluating reasoning performance.")

    analyze_complexity_trends(cycle_id)  # ✅ trace logs internally
    reflective_evolution()               # ✅ updates reasoning evolution

# agents/reflective_agent.py (append to bottom)
def reflective_evolution():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT p.reasoning_type, p.domain, COUNT(*) AS total, SUM(success) AS correct,
                   (SUM(success) / COUNT(*)) AS accuracy
            FROM task_performance p
            JOIN reasoning_evolution e ON p.reasoning_type = e.reasoning_type
            GROUP BY p.reasoning_type, p.domain
            HAVING total >= 10
        """)
        rows = cur.fetchall()

        for row in rows:
            rt = row.get("reasoning_type") if isinstance(row, dict) else row[0]
            domain = row.get("domain") if isinstance(row, dict) else row[1]
            accuracy_val = row.get("accuracy") if isinstance(row, dict) else row[4]
            if isinstance(accuracy_val, (int, float)):
                accuracy = float(accuracy_val)
            else:
                # If it's not a number (e.g., date or None), skip this row
                continue
            total_val = row.get("total") if isinstance(row, dict) else row[2]
            try:
                if isinstance(total_val, int):
                    total = total_val
                elif isinstance(total_val, float):
                    total = int(total_val)
                elif isinstance(total_val, str) and total_val.isdigit():
                    total = int(total_val)
                else:
                    # Skip if total_val is not a valid int (e.g., date or None)
                    continue
            except (TypeError, ValueError):
                # Skip this row if total is not a valid integer
                continue

            # 🧠 Log the performance evolution
            record_reasoning_evolution(
                cycle_id="reflection-summary",  # Use string label if not tied to exact cycle
                reasoning_type=rt,
                domain=domain,
                complexity_score=0,  # N/A for summary? Or calculate median if desired
                passed=(accuracy > 0.6),
                agent_name="reflective_agent"
            )

            # Existing logic to adjust active state
            if accuracy < 0.3 and total >= 20:
                cur.execute("UPDATE reasoning_types SET active = 0 WHERE name = %s", (str(rt),))
                print(f"[ReflectiveAgent] 🔻 Deactivated weak reasoning type: {rt}")
            elif accuracy > 0.6 and total >= 20:
                cur.execute("UPDATE reasoning_types SET active = 1 WHERE name = %s", (str(rt),))
                print(f"[ReflectiveAgent] 🔺 Reinforced strong type: {rt} (acc={accuracy:.2f})")

        conn.commit()


if __name__ == "__main__":
    run_reflection_cycle(cycle_id=str(uuid.uuid4()))
