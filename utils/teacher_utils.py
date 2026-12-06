import uuid
import datetime
import json
from typing import Dict, Any, cast
from db.connect import get_connection

def get_target_complexity_range(reasoning_type, domain):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        # Check curriculum_targets first (governed by planner_agent feedback loop)
        cur.execute("""
            SELECT target_min AS min_cx, target_max AS max_cx
            FROM curriculum_targets
            WHERE reasoning_type = %s AND domain = %s
        """, (reasoning_type, domain))
        row = cur.fetchone()
        if row and row.get("min_cx") is not None and row.get("max_cx") is not None:
            return (int(row["min_cx"]), int(row["max_cx"]))

        # Fallback to complexity_targets
        cur.execute("""
            SELECT min_cx, max_cx
            FROM complexity_targets
            WHERE reasoning_type = %s AND domain = %s
        """, (reasoning_type, domain))
        row = cur.fetchone()
        if row and row.get("min_cx") is not None and row.get("max_cx") is not None:
            return (int(row["min_cx"]), int(row["max_cx"]))
        return (1, 3)
    

def insert_task_to_cycle(task, cycle_id):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        task_id = task.get("task_id") or str(uuid.uuid4())
        timestamp = datetime.datetime.utcnow()
        task["task_id"] = task_id
        task["cycle_id"] = cycle_id
        task["created_at"] = timestamp
        task["updated_at"] = timestamp
        task.setdefault("status", "pending")
        task.setdefault("retry_count", 0)
        task.setdefault("reasoning_subtype", None)
        task.setdefault("description", "")
        task.setdefault("source_agent", "teacher_agent")

        # 🔐 Prepare fields with safe serialization
        program = task.get("program")
        input_data = json.dumps(task.get("input")) if not isinstance(task.get("input"), str) else task["input"]
        expected_output = json.dumps(task.get("expected_output")) if not isinstance(task.get("expected_output"), str) else task["expected_output"]
        examples = json.dumps(task.get("examples", []))

        # ✅ 1. Insert into task_queue (your actual table)
        cur.execute("""
            INSERT INTO task_queue (
                task_id, reasoning_type, reasoning_subtype, domain,
                program, input, expected_output,
                examples, status, retry_count, complexity_score, created_at, updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            task_id,
            task["reasoning_type"],
            task["reasoning_subtype"],
            task["domain"],
            program,
            input_data,
            expected_output,
            examples,
            task["status"],
            task["retry_count"],
            float(task.get("complexity_score", 1.0)),
            task["created_at"],
            task["updated_at"]
        ))

        # ✅ 2. Insert into cycle_log for audit trail
        cur.execute("""
            INSERT INTO cycle_log (
                id, cycle_id, timestamp, task_id,
                reasoning_type, domain, program, input, expected_output
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            str(uuid.uuid4()),
            cycle_id,
            timestamp,
            task_id,
            task["reasoning_type"],
            task["domain"],
            program,
            input_data,
            expected_output
        ))

        conn.commit()
        print(f"[TeacherAgent] 🧠 Generated new {task['reasoning_type']} task in {task['domain']}.")
        return task


