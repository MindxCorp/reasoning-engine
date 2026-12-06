from db.connect import get_connection

def record_reflection(
    cycle_id,
    agent_name,
    reflection,
    category=None,
    reasoning_type=None,
    domain=None,
    importance=0.0,
    task_id=None
):

    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
        INSERT INTO reflection_log (
            cycle_id,
            task_id,
            agent_name,
            reflection,
            category,
            reasoning_type,
            domain,
            importance_score
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        cycle_id,
        task_id,
        agent_name,
        reflection,
        category,
        reasoning_type,
        domain,
        importance
    ))

        conn.commit()
