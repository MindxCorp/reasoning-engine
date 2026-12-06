# memory/reasoning_evolution.py
from typing import Dict, Any, cast
from db.connect import get_connection

def update(task, student_output, test_results):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO task_performance (task_id, reasoning_type, domain, cycle_id, success)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            task["task_id"],
            task["reasoning_type"],
            task.get("domain", "general"),
            task["cycle_id"],
            test_results["correct"]
        ))
        conn.commit()
    print(f"[MemoryStore] ✅ Recorded performance for task {task['task_id']}")

def get_reasoning_performance_summary():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT reasoning_type, domain,
                   COUNT(*) AS total,
                   SUM(success) AS success
            FROM task_performance
            GROUP BY reasoning_type, domain
        """)
        results = cur.fetchall()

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
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO reasoning_evolution (cycle_id, reasoning_type, domain, complexity_score, passed, agent_name)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (cycle_id, reasoning_type, domain, complexity_score, passed, agent_name))
        conn.commit()
    print(f"[ReasoningEvolution] 📊 Logged result for {reasoning_type} ({'✅' if passed else '❌'}) in {domain}")


