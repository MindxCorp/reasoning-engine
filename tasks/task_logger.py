# tasks/task_logger.py
import json
import uuid
import datetime
from db.connect import get_connection

def log(task, student_output, test_results, cycle_id, timestamp):
    log_id = str(uuid.uuid4())

    reasoning_path_json = json.dumps(student_output.get("reasoning_path", []))
    evaluation_json = json.dumps(test_results)

    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO cycle_log (
                id, cycle_id, timestamp, task_id,
                reasoning_type, domain, program, input,
                expected_output, student_answer,
                reasoning_path, evaluation
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            log_id, cycle_id, timestamp, task["task_id"],
            task["reasoning_type"],
            task.get("domain", "general"),
            task["program"],
            task.get("input"),
            task.get("expected_output") or task.get("output"),
            student_output.get("final_answer"),
            reasoning_path_json,
            evaluation_json
        ))
        conn.commit()

    print(f"[TaskLogger] ✅ Logged reasoning cycle {cycle_id} to DB.")
