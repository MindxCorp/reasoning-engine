# agents/principal_agent.py

import uuid
from db.connect import get_connection
from utils.trace_logger import log_trace
from typing import Optional, Tuple, Set


def fetch_complexity_drop_reflections(limit: int = 20):
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                SELECT id, agent_name, phase, message, created_at
                FROM agent_trace_log
                WHERE phase = 'complexity_drop'
                ORDER BY created_at DESC
                LIMIT %s
            """, (limit,))
            return cur.fetchall()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _already_handled_drop(reasoning_type: str, domain: str, drop_point: int, trace_created_at) -> bool:
    """Prevents Principal Agent from re-applying the same old complexity_drop trace on every cycle."""
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                SELECT created_at
                FROM principal_decisions
                WHERE reasoning_type = %s
                  AND domain = %s
                  AND decision_type = 'lower_max_cx'
                  AND notes = %s
                ORDER BY created_at DESC
                LIMIT 1
            """, (reasoning_type, domain, f"Drop at complexity {drop_point}"))
            row = cur.fetchone()
            if not row or not row.get("created_at") or not trace_created_at:
                return False
            return str(row["created_at"]) >= str(trace_created_at)
    except Exception:
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass


def parse_complexity_reflection(msg: str) -> Tuple[Optional[str], Optional[str], Optional[int]]:
    # Example: "⚠️ Accuracy drop for deduction::math from 82.0% → 49.0% at complexity 6"
    try:
        parts = msg.split("for")[1].strip().split("from")[0].strip().split("::")
        reasoning_type = parts[0].strip()
        domain = parts[1].strip()
        cx_part = msg.split("complexity")[1].strip().split()[0]
        return reasoning_type, domain, int(cx_part)
    except Exception:
        return None, None, None


def lower_max_complexity(reasoning_type: str, domain: str, drop_point: int) -> Optional[int]:
    """
    Enforces an executive complexity ceiling across BOTH curriculum_targets and
    complexity_targets so Teacher Agent immediately respects the new cap.
    """
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("""
                SELECT target_min AS min_cx, target_max AS max_cx
                FROM curriculum_targets
                WHERE reasoning_type = %s AND domain = %s
            """, (reasoning_type, domain))
            row = cur.fetchone()

            if not row:
                cur.execute("""
                    SELECT min_cx, max_cx
                    FROM complexity_targets
                    WHERE reasoning_type = %s AND domain = %s
                """, (reasoning_type, domain))
                row = cur.fetchone()

            old_min, old_max = 1, 5
            if row and isinstance(row, dict):
                try:
                    old_min = max(1, int(row.get("min_cx") or 1))
                    old_max = max(1, int(row.get("max_cx") or 5))
                except (TypeError, ValueError):
                    old_min, old_max = 1, 5

            new_max = max(1, min(old_max, drop_point - 1))
            new_min = max(1, min(old_min, new_max))

            # Sync both curriculum_targets (primary read by Teacher) and complexity_targets
            cur.execute("SELECT 1 AS found FROM curriculum_targets WHERE reasoning_type = %s AND domain = %s LIMIT 1", (reasoning_type, domain))
            if cur.fetchone():
                cur.execute("""
                    UPDATE curriculum_targets
                    SET target_min = %s, target_max = %s, updated_at = NOW()
                    WHERE reasoning_type = %s AND domain = %s
                """, (new_min, new_max, reasoning_type, domain))
            else:
                cur.execute("""
                    INSERT INTO curriculum_targets (reasoning_type, domain, target_min, target_max, updated_at)
                    VALUES (%s, %s, %s, %s, NOW())
                """, (reasoning_type, domain, new_min, new_max))

            cur.execute("SELECT 1 AS found FROM complexity_targets WHERE reasoning_type = %s AND domain = %s LIMIT 1", (reasoning_type, domain))
            if cur.fetchone():
                cur.execute("""
                    UPDATE complexity_targets
                    SET min_cx = %s, max_cx = %s
                    WHERE reasoning_type = %s AND domain = %s
                """, (new_min, new_max, reasoning_type, domain))
            else:
                cur.execute("""
                    INSERT INTO complexity_targets (reasoning_type, domain, min_cx, max_cx, created_at)
                    VALUES (%s, %s, %s, %s, NOW())
                """, (reasoning_type, domain, new_min, new_max))

            # Log executive decision in principal_decisions
            cur.execute("""
                INSERT INTO principal_decisions (reasoning_type, domain, decision_type, value, notes)
                VALUES (%s, %s, 'lower_max_cx', %s, %s)
            """, (reasoning_type, domain, new_max, f"Drop at complexity {drop_point}"))
            conn.commit()
            return new_max
    finally:
        try:
            conn.close()
        except Exception:
            pass


def run_principal_cycle(cycle_id=None):
    reflections = fetch_complexity_drop_reflections()
    seen: Set[Tuple[str, str]] = set()
    enforced = 0

    for ref in reflections:
        message = str(ref["message"]) if isinstance(ref, dict) and "message" in ref else ""
        rt, domain, cx = parse_complexity_reflection(message)
        if not rt or not domain or cx is None or (rt, domain) in seen:
            continue
        if _already_handled_drop(rt, domain, cx, ref.get("created_at")):
            seen.add((rt, domain))
            continue

        new_max = lower_max_complexity(rt, domain, cx)
        if new_max is not None:
            enforced += 1
            log_trace(
                "principal_agent",
                "adjust_complexity",
                f"🛠 Enforced ceiling for {rt}::{domain} → max_cx={new_max} (synced curriculum + complexity targets)",
                cycle_id,
            )
        seen.add((rt, domain))

    if enforced == 0:
        log_trace(
            "principal_agent",
            "audit",
            "🏛️ Executive audit: curriculum ceilings aligned, no new complexity cliffs detected.",
            cycle_id,
        )


if __name__ == "__main__":
    run_principal_cycle(cycle_id=str(uuid.uuid4()))
