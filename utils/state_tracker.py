from db.connect import get_connection
from typing import cast, Dict, Any

def get_current_state(cycle_id=None):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT * FROM system_state WHERE id = 1")
        row = cur.fetchone()
        if not row:
            return {
                "current_cycle_id": None,
                "current_task_id": None,
                "next_agent": "teacher_agent",
                "current_task_mode": None
            }
        return row
    
    
def update_state(cycle_id, task_id, next_agent, mode=None):
    if mode == "running" and not task_id:
        raise ValueError("🚫 Cannot set mode='running' without a task_id!")

    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO system_state (
                id, current_cycle_id, current_task_id, next_agent, current_task_mode
            )
            VALUES (1, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                current_cycle_id = VALUES(current_cycle_id),
                current_task_id = VALUES(current_task_id),
                next_agent = VALUES(next_agent),
                current_task_mode = VALUES(current_task_mode),
                updated_at = CURRENT_TIMESTAMP
        """, (cycle_id, task_id, next_agent, mode))
        conn.commit()


def get_latest_cycle_id():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT current_cycle_id FROM system_state WHERE id = 1")
        row = cur.fetchone()
        row_dict = cast(Dict[str, Any], row)
        return row_dict["current_cycle_id"] if row else None        

    

