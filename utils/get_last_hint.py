from db.connect import get_connection

def get_last_hint(task_id: str) -> str:
    """
    Retrieves the most recent hint or reflection related to a specific task.
    Assumes tester_agent has logged reflection content with hints.
    """
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT reflection
            FROM reflection_log
            WHERE task_id = %s AND agent_name = 'tester_agent'
            ORDER BY created_at DESC
            LIMIT 1
        """, (task_id,))
        row = cur.fetchone()
        if not row:
            return "Review the known facts and reconsider your assumptions."
        from typing import cast, Dict, Any
        row = cast(Dict[str, Any], row)
        return row.get("reflection", "Review the known facts and reconsider your assumptions.")
