# distillation_builder.py
"""
Automated Distillation Harvester.
Extracts student reasoning attempts, tester verifications, hints, and reflections
from the execution pipeline and stages them into the distillation_dataset table.
"""

from db.connect import get_connection
from typing import List, Dict, Any


def fetch_new_records(conn) -> List[Dict[str, Any]]:
    with conn.cursor(dictionary=True) as cur:
        query = """
        SELECT
            t.task_id,
            t.cycle_id,
            t.reasoning_type,
            t.domain,
            t.complexity_score,
            s.answer          AS student_attempt,
            s.reasoning_path,
            s.attempt_number,
            u.test_result,
            u.hint_text       AS hint_given,
            u.final_outcome,
            r.reflection
        FROM task_queue AS t
        JOIN student_attempts AS s
          ON s.task_id = t.task_id
        JOIN tester_log AS u
          ON u.task_id = t.task_id AND u.attempt_number = s.attempt_number
        LEFT JOIN reflection_log AS r
          ON r.task_id = t.task_id
        LEFT JOIN distillation_dataset AS d
          ON d.task_id = t.task_id
         AND d.cycle_id = t.cycle_id
         AND d.attempt_number = s.attempt_number
        WHERE d.task_id IS NULL
        ORDER BY s.created_at ASC;
        """
        cur.execute(query)
        rows = cur.fetchall()
        return rows or []


def insert_records(conn, records: List[Dict[str, Any]]) -> int:
    if not records:
        return 0

    with conn.cursor(dictionary=True) as cur:
        for r in records:
            insert_sql = """
            INSERT INTO distillation_dataset (
                task_id, cycle_id, reasoning_type, domain, complexity_score,
                student_attempt, reasoning_path, attempt_number, test_result,
                hint_given, final_outcome, reflection
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cur.execute(insert_sql, (
                r.get("task_id"),
                r.get("cycle_id"),
                r.get("reasoning_type"),
                r.get("domain"),
                float(r.get("complexity_score") or 1.0),
                r.get("student_attempt"),
                r.get("reasoning_path"),
                int(r.get("attempt_number") or 1),
                r.get("test_result"),
                r.get("hint_given") or "",
                r.get("final_outcome") or "",
                r.get("reflection") or ""
            ))
        conn.commit()
    print(f"[DistillationBuilder] ✅ Staged {len(records)} new records into distillation_dataset.")
    return len(records)


def process_distillation_queue() -> int:
    """Entry point called automatically at the conclusion of cognitive cycles."""
    conn = get_connection()
    try:
        new_records = fetch_new_records(conn)
        return insert_records(conn, new_records)
    finally:
        conn.close()


if __name__ == "__main__":
    count = process_distillation_queue()
    print(f"Distillation queue processed: {count} new traces staged.")
