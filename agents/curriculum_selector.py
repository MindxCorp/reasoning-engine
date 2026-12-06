# agents/curriculum_selector.py

import random
from db.connect import get_connection

def select_curriculum_focus(limit=1):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        # 1. Frustration Zone: If any modality has success_rate < 80% (with at least 3 attempts), prioritize scaffolding
        cur.execute("""
            SELECT sa.reasoning_type, sa.domain,
                   COUNT(*) as total,
                   SUM(sa.passed) as correct,
                   (SUM(sa.passed) / COUNT(*)) AS success_rate
            FROM student_attempts sa
            LEFT JOIN reasoning_types r ON sa.reasoning_type = r.name
            WHERE (r.active = 1 OR r.name IS NULL)
              AND sa.reasoning_type IS NOT NULL
              AND sa.domain IS NOT NULL
            GROUP BY sa.reasoning_type, sa.domain
            HAVING total >= 3 AND success_rate < 0.80
            ORDER BY success_rate ASC, total DESC
            LIMIT 5
        """)
        struggling = cur.fetchall()
        if struggling:
            return [random.choice(struggling)]

        # 2. Comfort Zone: If modalities have success_rate > 90% (with at least 3 attempts), select them to escalate difficulty
        cur.execute("""
            SELECT sa.reasoning_type, sa.domain,
                   COUNT(*) as total,
                   SUM(sa.passed) as correct,
                   (SUM(sa.passed) / COUNT(*)) AS success_rate
            FROM student_attempts sa
            LEFT JOIN reasoning_types r ON sa.reasoning_type = r.name
            WHERE (r.active = 1 OR r.name IS NULL)
              AND sa.reasoning_type IS NOT NULL
              AND sa.domain IS NOT NULL
            GROUP BY sa.reasoning_type, sa.domain
            HAVING total >= 3 AND success_rate > 0.90
            ORDER BY total DESC, success_rate DESC
            LIMIT 5
        """)
        advancing = cur.fetchall()
        if advancing:
            return [random.choice(advancing)]

        return []

def get_active_reasoning_types():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT name, prototype FROM reasoning_types WHERE active = 1")
        return cur.fetchall()

def get_active_domains():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT domain
            FROM curriculum_domains
            WHERE active = TRUE
            ORDER BY priority DESC
        """)
        rows = cur.fetchall()

        if rows:
            return [row["domain"] for row in rows]

        cur.execute("""
            SELECT DISTINCT domain
            FROM task_performance
            WHERE domain IS NOT NULL
            ORDER BY domain
        """)
        fallback = cur.fetchall()

    return [row["domain"] for row in fallback]
