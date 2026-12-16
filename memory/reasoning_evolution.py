# memory/reasoning_evolution.py
from typing import Dict, Any, cast
from db.connect import get_connection


def record_task_performance(task: Dict[str, Any], passed: bool, cycle_id: str = None):
    """Records a resolved task's final outcome and calibrated complexity into task_performance."""
    conn = get_connection()
    try:
        raw_cx = task.get("complexity_score", 1)
        try:
            cx_int = max(1, min(10, int(round(float(raw_cx)))))
        except Exception:
            cx_int = 1
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                INSERT INTO task_performance (
                    task_id, reasoning_type, reasoning_subtype, domain,
                    cycle_id, complexity_score, success
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                task.get("task_id"),
                task.get("reasoning_type"),
                task.get("reasoning_subtype"),
                task.get("domain", "general"),
                cycle_id or task.get("cycle_id"),
                cx_int,
                1 if passed else 0,
            ))
            conn.commit()
        print(
            f"[MemoryStore] ✅ Recorded task_performance for {task.get('reasoning_type')}::"
            f"{task.get('domain', 'general')} cx={cx_int} ({'PASS' if passed else 'FAIL'})"
        )
    finally:
        try:
            conn.close()
        except Exception:
            pass


def update(task, student_output, test_results):
    passed = bool(test_results.get("correct") or test_results.get("passed"))
    record_task_performance(task, passed, cycle_id=task.get("cycle_id"))


def get_reasoning_performance_summary():
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                SELECT reasoning_type, domain,
                       COUNT(*) AS total,
                       SUM(success) AS success
                FROM task_performance
                GROUP BY reasoning_type, domain
            """)
            results = cur.fetchall()
    finally:
        try:
            conn.close()
        except Exception:
            pass

    # Return formatted dict
    summary = {}
    for row_raw in results:
        row = cast(Dict[str, Any], row_raw)
        key = f"{row['reasoning_type']}::{row['domain']}"
        summary[key] = {
            "total": row["total"],
            "success": row["success"],
            "failures": row["total"] - row["success"]
        }
    return summary


def record_reasoning_evolution(cycle_id, reasoning_type, domain, complexity_score, passed, agent_name):
    conn = get_connection()
    try:
        try:
            cx_int = max(1, min(10, int(round(float(complexity_score or 1)))))
        except Exception:
            cx_int = 1
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                INSERT INTO reasoning_evolution (cycle_id, reasoning_type, domain, complexity_score, passed, agent_name)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (cycle_id, reasoning_type, domain, cx_int, 1 if passed else 0, agent_name))
            conn.commit()
        print(f"[ReasoningEvolution] 📊 Logged result for {reasoning_type} ({'✅' if passed else '❌'}) in {domain} cx={cx_int}")
    finally:
        try:
            conn.close()
        except Exception:
            pass


