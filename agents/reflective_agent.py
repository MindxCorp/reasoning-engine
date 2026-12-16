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
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                SELECT reasoning_type, domain, complexity_score,
                       COUNT(*) as total,
                       SUM(success) as correct,
                       (SUM(success) / COUNT(*)) AS accuracy
                FROM task_performance
                WHERE complexity_score >= 1
                GROUP BY reasoning_type, domain, complexity_score
                HAVING total >= 2
                ORDER BY reasoning_type, domain, complexity_score
            """)
            rows = cur.fetchall()

            # Check recently emitted complexity_drop alerts so we don't spam the same cliff every cycle
            cur.execute("""
                SELECT message
                FROM agent_trace_log
                WHERE agent_name = 'reflective_agent'
                  AND phase = 'complexity_drop'
                  AND created_at >= NOW() - INTERVAL 1 HOUR
            """)
            recent_drop_msgs = [str(r.get("message") or "") for r in cur.fetchall()]
    finally:
        try:
            conn.close()
        except Exception:
            pass

    drop_offs = []

    for (rtype, domain), group in group_by_reasoning(rows).items():
        previous_accuracy = None
        for cx in sorted(group.keys()):
            acc = float(group[cx]["accuracy"])
            if previous_accuracy is not None and acc < previous_accuracy - 0.25:
                marker = f"for {rtype}::{domain} from"
                cx_marker = f"at complexity {cx}"
                already_flagged = any(marker in m and cx_marker in m for m in recent_drop_msgs)
                msg = (
                    f"⚠️ Accuracy drop for {rtype}::{domain} from "
                    f"{previous_accuracy:.1%} → {acc:.1%} at complexity {cx}"
                )
                drop_offs.append((rtype, domain, cx))
                if not already_flagged:
                    log_trace("reflective_agent", "complexity_drop", msg, cycle_id)
                    record_reflection(
                        cycle_id=cycle_id,
                        agent_name="reflective_agent",
                        reasoning_type=rtype,
                        domain=domain,
                        reflection=msg,
                        category="complexity_trend",
                        importance=1.0,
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

    drop_offs = analyze_complexity_trends(cycle_id)
    summary = reflective_evolution(cycle_id)
    if summary:
        log_trace("reflective_agent", "audit", summary, cycle_id)


def reflective_evolution(cycle_id=None):
    """
    Audits per-(reasoning_type, domain) performance directly from task_performance
    (no Cartesian join, no fake complexity_score=0 writes, and never permanently
    disables core reasoning modalities).
    """
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                SELECT reasoning_type, domain,
                       COUNT(*) AS total,
                       SUM(success) AS correct,
                       (SUM(success) / COUNT(*)) AS accuracy,
                       AVG(complexity_score) AS avg_cx
                FROM task_performance
                WHERE reasoning_type IS NOT NULL AND domain IS NOT NULL
                GROUP BY reasoning_type, domain
                ORDER BY total DESC
            """)
            rows = cur.fetchall()
    finally:
        try:
            conn.close()
        except Exception:
            pass

    if not rows:
        return "🔍 Reflective audit: waiting for first resolved task_performance entries."

    weak = []
    strong = []
    for row in rows:
        rt = row.get("reasoning_type")
        domain = row.get("domain")
        total = int(row.get("total") or 0)
        acc = float(row.get("accuracy") or 0.0)
        if total >= 5 and acc < 0.60:
            weak.append(f"{rt}::{domain} ({acc:.0%})")
        elif total >= 5 and acc >= 0.85:
            strong.append(f"{rt}::{domain} ({acc:.0%})")

    parts = [f"🔍 Audited {len(rows)} module(s) in task_performance"]
    if strong:
        parts.append(f"strong: {', '.join(strong[:3])}")
    if weak:
        parts.append(f"needs scaffolding: {', '.join(weak[:3])}")
    return " | ".join(parts)


if __name__ == "__main__":
    run_reflection_cycle(cycle_id=str(uuid.uuid4()))
