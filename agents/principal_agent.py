# agents/principal_agent.py

import uuid
from db.connect import get_connection
from utils.trace_logger import log_trace
from typing import Optional, Tuple, Set


def fetch_complexity_drop_reflections(limit: int = 20):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT agent_name, phase, message, created_at
            FROM agent_trace_log
            WHERE phase = 'complexity_drop'
            ORDER BY created_at DESC
            LIMIT %s
        """, (limit,))
        return cur.fetchall()


def parse_complexity_reflection(msg: str) -> Tuple[Optional[str], Optional[str], Optional[int]]:
    # Example: "⚠️ Accuracy drop for deduction::math from 82.0% → 49.0% at complexity 6"
    try:
        parts = msg.split("for")[1].strip().split("from")[0].strip().split("::")
        reasoning_type = parts[0]
        domain = parts[1]
        cx_part = msg.split("complexity")[1].strip()
        return reasoning_type, domain, int(cx_part)
    except:
        return None, None, None


def lower_max_complexity(reasoning_type: str, domain: str, drop_point: int) -> Optional[int]:
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT min_cx, max_cx
            FROM complexity_targets
            WHERE reasoning_type = %s AND domain = %s
        """, (reasoning_type, domain))
        row = cur.fetchone()

        if row and isinstance(row, dict):
            max_cx_val = row.get("max_cx", 5)
            try:
                if isinstance(max_cx_val, (int, float, str)):
                    old_max = int(max_cx_val)
                else:
                    old_max = 5
            except (TypeError, ValueError):
                old_max = 5
            new_max = max(1, min(old_max, drop_point - 1))
            cur.execute("""
                UPDATE complexity_targets
                SET max_cx = %s
                WHERE reasoning_type = %s AND domain = %s
            """, (new_max, reasoning_type, domain))
        else:
            new_max = max(1, drop_point - 1)
            cur.execute("""
                INSERT INTO complexity_targets (reasoning_type, domain, min_cx, max_cx)
                VALUES (%s, %s, %s, %s)
            """, (reasoning_type, domain, 1, new_max))

        # Log decision in principal_decisions
        cur.execute("""
            INSERT INTO principal_decisions (reasoning_type, domain, decision_type, value, notes)
            VALUES (%s, %s, 'lower_max_cx', %s, %s)
        """, (reasoning_type, domain, new_max, f"Drop at complexity {drop_point}"))
        conn.commit()
        return new_max


def run_principal_cycle(cycle_id=None):
    reflections = fetch_complexity_drop_reflections()
    seen: Set[Tuple[str, str]] = set()

    for ref in reflections:
        message = str(ref["message"]) if isinstance(ref, dict) and "message" in ref else ""
        rt, domain, cx = parse_complexity_reflection(message)
        if not rt or not domain or cx is None or (rt, domain) in seen:
            continue

        new_max = lower_max_complexity(rt, domain, cx)
        if new_max is not None:
            log_trace("principal_agent", "adjust_complexity",
                      f"🛠 Reduced max complexity for {rt}::{domain} to {new_max}", cycle_id)
        seen.add((rt, domain))


if __name__ == "__main__":
    run_principal_cycle(cycle_id=str(uuid.uuid4()))
