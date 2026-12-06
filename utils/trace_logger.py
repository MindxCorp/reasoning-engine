# utils/trace_logger.py

from db.connect import get_connection
from datetime import datetime

def log_trace(agent, phase, message, cycle_id=None):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO agent_trace_log (cycle_id, agent_name, phase, message)
            VALUES (%s, %s, %s, %s)
        """, (cycle_id, agent, phase, message))
        conn.commit()

    # Optional live display
    print(f"[{agent} | {phase}] {message}")
