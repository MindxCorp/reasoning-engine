# distillation_builder.py
"""
Automated Distillation Harvester.
Extracts student reasoning attempts, tester verifications, hints, and reflections
from the execution pipeline and stages them into the distillation_dataset table.
"""

from db.connect import get_connection
from typing import List, Dict, Any


def fetch_new_records(conn) -> List[Dict[str, Any]]:
    """
    Fetches newly completed `(task_id, attempt_number)` attempts not yet present in
    `distillation_dataset`. Deduplicates in Python by `(task_id, attempt_number)` so
    multi-row joins against `tester_log` or `reflection_log` never multiply rows.
    """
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
         AND d.attempt_number = s.attempt_number
        WHERE d.task_id IS NULL
        ORDER BY s.created_at ASC;
        """
        cur.execute(query)
        rows = cur.fetchall() or []

    # Deduplicate by (task_id, attempt_number), keeping the latest/richest entry
    deduped: Dict[tuple, Dict[str, Any]] = {}
    for row in rows:
        key = (row.get("task_id"), int(row.get("attempt_number") or 1))
        prev = deduped.get(key)
        if prev is None:
            deduped[key] = row
        else:
            # Prefer passing result or non-empty reflection/hint
            if (row.get("test_result") == "pass" and prev.get("test_result") != "pass") or (
                row.get("reflection") and not prev.get("reflection")
            ):
                deduped[key] = row
    return list(deduped.values())


def deduplicate_distillation_table(conn) -> int:
    """
    Removes duplicate `(task_id, attempt_number)` rows from `distillation_dataset`,
    keeping the single earliest/best row per unique attempt. Returns rows removed.
    """
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT COUNT(*) AS cnt FROM distillation_dataset")
        before = int((cur.fetchone() or {}).get("cnt") or 0)
        if before == 0:
            return 0

        # Works cleanly in both SQLite and MySQL
        cur.execute("""
            DELETE FROM distillation_dataset
            WHERE id NOT IN (
                SELECT keep_id FROM (
                    SELECT MIN(id) AS keep_id
                    FROM distillation_dataset
                    GROUP BY task_id, attempt_number
                ) AS keepers
            )
        """)
        conn.commit()
        cur.execute("SELECT COUNT(*) AS cnt FROM distillation_dataset")
        after = int((cur.fetchone() or {}).get("cnt") or 0)
    removed = max(0, before - after)
    if removed > 0:
        print(f"[DistillationBuilder] 🧹 Deduplicated distillation_dataset: {before:,} -> {after:,} rows ({removed:,} duplicates removed).")
    return removed


def insert_records(conn, records: List[Dict[str, Any]]) -> int:
    if not records:
        return 0

    with conn.cursor(dictionary=True) as cur:
        inserted = 0
        for r in records:
            tid = r.get("task_id")
            att = int(r.get("attempt_number") or 1)
            cur.execute(
                "SELECT 1 AS ex FROM distillation_dataset WHERE task_id = %s AND attempt_number = %s LIMIT 1",
                (tid, att),
            )
            if cur.fetchone():
                continue

            insert_sql = """
            INSERT INTO distillation_dataset (
                task_id, cycle_id, reasoning_type, domain, complexity_score,
                student_attempt, reasoning_path, attempt_number, test_result,
                hint_given, final_outcome, reflection
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cur.execute(insert_sql, (
                tid,
                r.get("cycle_id"),
                r.get("reasoning_type"),
                r.get("domain"),
                float(r.get("complexity_score") or 1.0),
                r.get("student_attempt"),
                r.get("reasoning_path"),
                att,
                r.get("test_result"),
                r.get("hint_given") or "",
                r.get("final_outcome") or "",
                r.get("reflection") or ""
            ))
            inserted += 1
        conn.commit()
    print(f"[DistillationBuilder] ✅ Staged {inserted} new unique records into distillation_dataset.")
    return inserted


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
