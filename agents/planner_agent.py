# agents/planner_agent.py

import datetime
import uuid
from db.connect import get_connection
from typing import List, Dict, Any, cast
from utils.trace_logger import log_trace

def fetch_recent_reflections(limit=10):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT tool_name, action, success_rate, timestamp
            FROM tool_reflections
            ORDER BY timestamp DESC
            LIMIT %s
        """, (limit,))
        return cur.fetchall()

def insert_task(task_type, description, target_tool):
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                SELECT 1 AS found
                FROM agent_tasks
                WHERE type = %s AND description = %s AND target_tool = %s AND status = 'pending'
                LIMIT 1
            """, (task_type, description, target_tool))
            if cur.fetchone():
                return False
            cur.execute("""
                INSERT INTO agent_tasks (id, type, description, target_tool, status)
                VALUES (%s, %s, %s, %s, 'pending')
            """, (str(uuid.uuid4()), task_type, description, target_tool))
            conn.commit()
            return True
    finally:
        try:
            conn.close()
        except Exception:
            pass

def fetch_newly_mutated_types(limit: int = 5) -> List[str]:
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT reasoning_type
            FROM (
                SELECT reasoning_type, MAX(created_at) AS last_seen
                FROM reasoning_evolution
                GROUP BY reasoning_type
            ) AS latest
            ORDER BY last_seen DESC
            LIMIT %s
        """, (limit,))
        
        rows = cast(List[Dict[str, Any]], cur.fetchall())
        return [row["reasoning_type"] for row in rows]
    
def detect_failure_clusters(threshold=3):
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                SELECT reasoning_type, domain, complexity_score,
                       COUNT(*) AS total_failures
                FROM reasoning_evolution
                WHERE passed = 0
                  AND complexity_score >= 1
                  AND agent_name = 'tester_agent'
                  AND created_at >= NOW() - INTERVAL 1 HOUR
                GROUP BY reasoning_type, domain, complexity_score
                HAVING total_failures >= %s
            """, (threshold,))
            return cur.fetchall()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def detect_success_clusters(threshold=5, min_accuracy=0.85):
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                SELECT reasoning_type, domain, complexity_score,
                       COUNT(*) AS total_attempts,
                       SUM(passed) AS successful_attempts,
                       (SUM(passed) / COUNT(*)) AS accuracy
                FROM reasoning_evolution
                WHERE complexity_score >= 1
                  AND agent_name = 'tester_agent'
                  AND created_at >= NOW() - INTERVAL 1 HOUR
                GROUP BY reasoning_type, domain, complexity_score
                HAVING total_attempts >= %s AND accuracy >= %s
            """, (threshold, min_accuracy))
            return cur.fetchall()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _upsert_targets(reasoning_type, domain, lower_cx, upper_cx):
    """
    Safely upserts (reasoning_type, domain) into both curriculum_targets and
    complexity_targets across MySQL and SQLite without tripping MySQL's
    rowcount==0 behavior on unchanged UPDATE values (error 1062).
    """
    lower_cx = max(1, int(lower_cx))
    upper_cx = max(lower_cx, min(10, int(upper_cx)))
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            # 1. Upsert curriculum_targets
            cur.execute("""
                SELECT 1 AS found
                FROM curriculum_targets
                WHERE reasoning_type = %s AND domain = %s
                LIMIT 1
            """, (reasoning_type, domain))
            if cur.fetchone():
                cur.execute("""
                    UPDATE curriculum_targets
                    SET target_min = %s, target_max = %s, updated_at = NOW()
                    WHERE reasoning_type = %s AND domain = %s
                """, (lower_cx, upper_cx, reasoning_type, domain))
            else:
                try:
                    cur.execute("""
                        INSERT INTO curriculum_targets (reasoning_type, domain, target_min, target_max, updated_at)
                        VALUES (%s, %s, %s, %s, NOW())
                    """, (reasoning_type, domain, lower_cx, upper_cx))
                except Exception:
                    cur.execute("""
                        UPDATE curriculum_targets
                        SET target_min = %s, target_max = %s, updated_at = NOW()
                        WHERE reasoning_type = %s AND domain = %s
                    """, (lower_cx, upper_cx, reasoning_type, domain))

            # 2. Upsert complexity_targets
            cur.execute("""
                SELECT 1 AS found
                FROM complexity_targets
                WHERE reasoning_type = %s AND domain = %s
                LIMIT 1
            """, (reasoning_type, domain))
            if cur.fetchone():
                cur.execute("""
                    UPDATE complexity_targets
                    SET min_cx = %s, max_cx = %s
                    WHERE reasoning_type = %s AND domain = %s
                """, (lower_cx, upper_cx, reasoning_type, domain))
            else:
                try:
                    cur.execute("""
                        INSERT INTO complexity_targets (reasoning_type, domain, min_cx, max_cx, created_at)
                        VALUES (%s, %s, %s, %s, NOW())
                    """, (reasoning_type, domain, lower_cx, upper_cx))
                except Exception:
                    cur.execute("""
                        UPDATE complexity_targets
                        SET min_cx = %s, max_cx = %s
                        WHERE reasoning_type = %s AND domain = %s
                    """, (lower_cx, upper_cx, reasoning_type, domain))

            conn.commit()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def adjust_target_band(reasoning_type, domain, lower_cx, upper_cx):
    _upsert_targets(reasoning_type, domain, lower_cx, upper_cx)


def update_curriculum_target(reasoning_type, domain, new_min, new_max):
    _upsert_targets(reasoning_type, domain, new_min, new_max)


def run_85_percent_homeostat(cycle_id=None, window_size=20):
    """
    Cybernetic 85% Homeostat Governor (Wiener / Ashby / Nature Communications '85% Rule').
    Evaluates each (reasoning_type, domain) over its RECENT sliding window (last `window_size`
    attempts) so recent progress is reflected immediately without historical lock-in:
    - If Recent Accuracy > 90% (Comfort Zone):
        Escalates complexity (C_max = min(10, C_max + 1)) to challenge the student.
    - If Recent Accuracy < 80% (Frustration Zone):
        Scaffolds / decelerates complexity (C_max = max(1, C_max - 1)) to re-stabilize.
    - If 80% <= Recent Accuracy <= 90%:
        Maintains optimal learning balance (maximal learning gradient).
    Returns the set of (reasoning_type, domain) pairs calibrated in this pass.
    """
    from collections import defaultdict

    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                SELECT reasoning_type, domain, passed
                FROM student_attempts
                WHERE reasoning_type IS NOT NULL AND domain IS NOT NULL
                ORDER BY created_at DESC
                LIMIT 600
            """)
            recent_attempts = cur.fetchall()

            cur.execute("SELECT reasoning_type, domain, target_min, target_max FROM curriculum_targets")
            target_map = {
                (r["reasoning_type"], r["domain"]): (int(r["target_min"]), int(r["target_max"]))
                for r in cur.fetchall()
            }
    finally:
        try:
            conn.close()
        except Exception:
            pass

    windows = defaultdict(list)
    for rec in recent_attempts:
        key = (rec["reasoning_type"], rec["domain"])
        if len(windows[key]) < window_size:
            windows[key].append(1 if rec.get("passed") else 0)

    escalations = 0
    scaffoldings = 0
    optimal_count = 0
    calibrated_pairs = set()

    for (rtype, domain), outcomes in windows.items():
        n = len(outcomes)
        if n < 3:
            continue
        acc = sum(outcomes) / n
        curr_min, curr_max = target_map.get((rtype, domain), (1, 3))

        # 1. COMFORT ZONE: Recent Accuracy > 90% -> Escalate Complexity
        if acc > 0.90:
            if curr_max < 10:
                new_max = min(10, curr_max + 1)
                new_min = max(1, new_max - 2)
                update_curriculum_target(rtype, domain, new_min, new_max)
                calibrated_pairs.add((rtype, domain))
                escalations += 1
                msg = f"🚀 [85% Homeostat] Escalating {rtype}::{domain} -> cx=[{new_min}-{new_max}] (Recent Acc: {acc:.1%}, n={n})"
                print(f"[PlannerAgent] {msg}")
                if escalations <= 3:
                    log_trace("planner_agent", "escalation", msg, cycle_id)

        # 2. FRUSTRATION ZONE: Recent Accuracy < 80% -> Scaffold / Decelerate
        elif acc < 0.80:
            if curr_max > 1:
                new_max = max(1, curr_max - 1)
                new_min = 1
                adjust_target_band(rtype, domain, new_min, new_max)
                calibrated_pairs.add((rtype, domain))
                scaffoldings += 1
                msg = f"📉 [85% Homeostat] Scaffolding {rtype}::{domain} -> cx=[{new_min}-{new_max}] (Recent Acc: {acc:.1%}, n={n})"
                print(f"[PlannerAgent] {msg}")
                if scaffoldings <= 3:
                    log_trace("planner_agent", "scaffold", msg, cycle_id)

        # 3. OPTIMAL 85% LEARNING ZONE (80% - 90%)
        else:
            optimal_count += 1
            calibrated_pairs.add((rtype, domain))

    total_audited = sum(1 for v in windows.values() if len(v) >= 3)
    summary_msg = (
        f"⚖️ [85% Homeostat] Audited {total_audited} active module(s): "
        f"{optimal_count} optimal, {escalations} escalated, {scaffoldings} scaffolded."
    )
    log_trace("planner_agent", "homeostasis", summary_msg, cycle_id)
    print(f"[PlannerAgent] {summary_msg}")
    return calibrated_pairs


def run_planner_cycle(cycle_id=None):
    # 🎯 Primary Cybernetic Feedback: Run the windowed 85% Homeostat Governor
    homeostat_pairs = run_85_percent_homeostat(cycle_id)

    reflections = fetch_recent_reflections()

    # Priority 1: test recently mutated types
    evolved_types = fetch_newly_mutated_types()
    for etype in evolved_types:
        insert_task("evaluate_mutation", f"Test new reasoning variant '{etype}' in problem generation.", target_tool="teacher_agent")

    for ref in reflections:
        if isinstance(ref, dict):
            tool = ref["tool_name"]
            action = ref["action"]
        else:
            tool = ref[0]
            action = ref[1]

        if action == "consider_disabling":
            insert_task("tool_fix", f"Repair failing tool '{tool}' to improve reliability.", tool)
        elif action == "flag_for_review":
            insert_task("tool_review", f"Review borderline tool '{tool}' for improvements.", tool)
        elif action == "performing_well":
            insert_task("extend_tool", f"Consider extending '{tool}' to support more reasoning types.", tool)

    # Secondary micro-cluster check (only for pairs NOT already governed by Homeostat this cycle)
    failures = detect_failure_clusters()
    acted_failures = 0
    for f in failures:
        if isinstance(f, dict):
            reasoning_type = f['reasoning_type']
            domain = f['domain']
            complexity_score = f['complexity_score']
        else:
            reasoning_type = f[0]
            domain = f[1]
            complexity_score = f[2]

        if (reasoning_type, domain) in homeostat_pairs:
            continue

        if isinstance(complexity_score, int):
            complexity_score_int = complexity_score
        elif isinstance(complexity_score, str) and complexity_score.isdigit():
            complexity_score_int = int(complexity_score)
        else:
            continue

        if complexity_score_int > 1:
            if acted_failures < 2:
                log_trace(
                    "planner_agent",
                    "warning",
                    f"⚠️ Failure cluster detected: {reasoning_type}::{domain} cx={complexity_score_int} → scaffolding",
                    cycle_id,
                )
            adjust_target_band(
                reasoning_type=reasoning_type,
                domain=domain,
                lower_cx=max(1, complexity_score_int - 1),
                upper_cx=max(1, complexity_score_int - 1),
            )
            acted_failures += 1

    successes = detect_success_clusters()
    for s in successes:
        if isinstance(s, dict):
            reasoning_type = s['reasoning_type']
            domain = s['domain']
            complexity_score = s['complexity_score']
        else:
            reasoning_type = s[0]
            domain = s[1]
            complexity_score = s[2]

        if (reasoning_type, domain) in homeostat_pairs:
            continue

        if isinstance(complexity_score, int):
            complexity_score_int = complexity_score
        elif isinstance(complexity_score, str) and complexity_score.isdigit():
            complexity_score_int = int(complexity_score)
        else:
            continue

        if complexity_score_int < 10:
            new_max = min(10, complexity_score_int + 1)
            new_min = max(1, new_max - 1)
            log_trace(
                "planner_agent",
                "growth",
                f"📈 High performance in {reasoning_type}::{domain} cx={complexity_score_int} → cx=[{new_min}-{new_max}]",
                cycle_id,
            )
            update_curriculum_target(
                reasoning_type=reasoning_type,
                domain=domain,
                new_min=new_min,
                new_max=new_max,
            )


if __name__ == "__main__":
    run_planner_cycle()
