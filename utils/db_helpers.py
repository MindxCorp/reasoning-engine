from db.connect import get_connection

def record_reasoning_evolution(cycle_id, reasoning_type, domain, complexity_score, passed, agent_name):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO reasoning_evolution (
                cycle_id, reasoning_type, domain, complexity_score, passed, agent_name
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            cycle_id,
            reasoning_type,
            domain,
            complexity_score,
            int(passed),
            agent_name
        ))
        conn.commit()
