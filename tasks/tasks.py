# tasks/tasks.py
import uuid
import json
from db.connect import get_connection
from utils.trace_logger import log_trace
from typing import cast, Dict, Any

def refresh_task_by_id(task_id):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT * FROM task_queue WHERE task_id = %s", (task_id,))
        return cur.fetchone()
    
def update_task_with_student_output(task_id, answer, reasoning_path):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            UPDATE task_queue
            SET student_output = %s,
                student_reasoning = %s,
                updated_at = NOW()
            WHERE task_id = %s
        """, (
            answer,
            "\n".join(reasoning_path),
            task_id
        ))
        conn.commit()


def get_pending_tasks():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT task_id, retry_count
            FROM task_queue
            WHERE status = 'pending'
            ORDER BY created_at ASC
            LIMIT 10
        """)
        return cur.fetchall()

def get_task_by_id(task_id):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT * FROM task_queue WHERE task_id = %s", (task_id,))
        row = cur.fetchone()
        if not row:
            cur.execute("SELECT * FROM cycle_log WHERE task_id = %s", (task_id,))
            row = cur.fetchone()
        if not row:
            return None

        # 🧼 Normalize examples field
        row = dict(cast(Dict[str, Any], row))

        examples_raw = row.get("examples")
        if isinstance(examples_raw, str):
            try:
                row["examples"] = json.loads(examples_raw)
            except Exception:
                row["examples"] = []
        elif examples_raw is None:
            row["examples"] = []

        return row

def set_final_result(task_id, result_status):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            UPDATE task_queue
            SET status = %s, updated_at = NOW()
            WHERE task_id = %s
        """, (result_status, task_id))
        conn.commit()

def increment_retry_count(task_id):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            UPDATE task_queue
            SET retry_count = retry_count + 1,
                updated_at = NOW()
            WHERE task_id = %s
        """, (task_id,))
        conn.commit()


def get_tasks_ready_for_testing():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT *
            FROM task_queue
            WHERE status = 'student_attempted'
            ORDER BY updated_at ASC
            LIMIT 10
        """)
        return cur.fetchall()
    
def set_status(task_id, status):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            UPDATE task_queue
            SET status = %s, updated_at = NOW()
            WHERE task_id = %s
        """, (status, task_id))
        conn.commit()

def log_student_attempt(task_id, cycle_id, agent_name, reasoning_type, domain, answer, reasoning_path, passed, attempt_number):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO student_attempts (
                attempt_id, task_id, cycle_id, agent_name,
                reasoning_type, domain, answer, reasoning_path,
                passed, attempt_number
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            str(uuid.uuid4()), task_id, cycle_id, agent_name,
            reasoning_type, domain, answer, "\n".join(reasoning_path),
            passed, attempt_number
        ))
        conn.commit()

def log_tester_result(task_id, cycle_id, attempt_number, test_result, hint_text, final_outcome):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO tester_log (
                task_id, cycle_id, attempt_number,
                test_result, hint_text, final_outcome
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            task_id, cycle_id, attempt_number,
            test_result, hint_text, final_outcome
        ))
        conn.commit()        

def update_student_attempt_outcome(task_id, attempt_number, passed: bool):
    """Authoritatively updates the pass/fail result of a student attempt following tester evaluation."""
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        val = 1 if passed else 0
        cur.execute("""
            UPDATE student_attempts
            SET passed = %s
            WHERE task_id = %s AND attempt_number = %s
        """, (val, task_id, attempt_number))
        if cur.rowcount == 0:
            cur.execute("""
                UPDATE student_attempts
                SET passed = %s
                WHERE task_id = %s
                ORDER BY created_at DESC
                LIMIT 1
            """, (val, task_id))
        conn.commit()


