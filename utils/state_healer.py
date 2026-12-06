import uuid
import datetime
from db.connect import get_connection
from utils.trace_logger import log_trace
from agents import teacher_agent

def heal_system_state():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT * FROM system_state WHERE id = 1")
        row = cur.fetchone()

        if not row:
            # 🚀 Start fresh
            cycle_id = str(uuid.uuid4())
            log_trace("state_healer", "fix", f"🧪 Initializing system with new cycle {cycle_id}")

            # Create new cycle_log row (empty shell)
            cur.execute("""
                INSERT INTO cycle_log (id, cycle_id, timestamp, task_id, reasoning_type, domain, program)
                VALUES (%s, %s, NOW(), NULL, NULL, NULL, NULL)
            """, (str(uuid.uuid4()), cycle_id))
            conn.commit()

            # Let teacher generate task
            task = teacher_agent.run_teacher_cycle(cycle_id)

            if not task:
                log_trace("state_healer", "error", "❌ Teacher failed to generate initial task.")
                return

            # Seed system_state to assign task to student
            cur.execute("""
                INSERT INTO system_state (id, current_cycle_id, current_task_id, next_agent, current_task_mode, updated_at)
                VALUES (1, %s, %s, 'student_agent', 'running', NOW())
            """, (cycle_id, task["task_id"]))
            conn.commit()

            log_trace("state_healer", "fix", f"🌱 Seeded system_state with task {task['task_id']} for student_agent")
            return
