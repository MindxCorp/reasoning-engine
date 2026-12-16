# agents/curriculum_selector.py
"""
Balanced, Windowed Curriculum Selector for the 85% Homeostat.

Fixes historical starvation where a single modality/domain with hundreds of old
failures (<80% all-time accuracy) would monopolize 100% of future cycles.
Instead, it combines:
  1. Recent sliding-window accuracy (last `WINDOW_PER_PAIR` attempts per pair)
  2. Active exploration of under-sampled reasoning types & domains
  3. Anti-back-to-back diversity (avoids repeating the exact last task pair)
"""

import random
from collections import defaultdict
from db.connect import get_connection

WINDOW_PER_PAIR = 20          # Evaluate each (type, domain) on its most recent N attempts
MIN_SAMPLES_FOR_ZONE = 3      # Minimum recent attempts before classifying struggling/advancing
EXPLORATION_FLOOR = 5         # Target minimum attempts per reasoning type before heavy exploitation


def _get_recent_task_pair(cur):
    """Returns the most recent (reasoning_type, domain) generated in task_queue, or None."""
    try:
        cur.execute("""
            SELECT reasoning_type, domain
            FROM task_queue
            WHERE reasoning_type IS NOT NULL AND domain IS NOT NULL
            ORDER BY created_at DESC
            LIMIT 1
        """)
        row = cur.fetchone()
        if row:
            return (row["reasoning_type"], row["domain"])
    except Exception:
        pass
    return None


def _pick_avoiding_last(candidates, last_pair):
    if not candidates:
        return None
    filtered = [c for c in candidates if (c["reasoning_type"], c["domain"]) != last_pair]
    pool = filtered if filtered else candidates
    return random.choice(pool)


def select_curriculum_focus(limit=1):
    """
    Selects the next (reasoning_type, domain) focus using an epsilon-balanced
    85% Homeostat policy:
      - Computes recent windowed accuracy (last 20 attempts per pair) from student_attempts.
      - Identifies under-sampled active reasoning types/domains so all 12 modalities grow.
      - Balances:
          * Exploration / Coverage (~45–60% when under-sampled modalities exist, ~25% otherwise)
          * Frustration Zone scaffolding (recent accuracy < 80%)
          * Comfort Zone escalation (recent accuracy > 90%)
      - Prevents back-to-back repetition of the exact same (reasoning_type, domain).
    """
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            # Active reasoning types & domains
            cur.execute("SELECT name FROM reasoning_types WHERE active = 1")
            active_types = [r["name"] for r in cur.fetchall() if r.get("name")]

            cur.execute("""
                SELECT domain
                FROM curriculum_domains
                WHERE active = TRUE
                ORDER BY priority DESC
            """)
            active_domains = [r["domain"] for r in cur.fetchall() if r.get("domain")]
            if not active_domains:
                active_domains = ["logic", "math", "physics", "ethics", "biology", "general"]

            last_pair = _get_recent_task_pair(cur)

            # Total attempts per reasoning type (for coverage balancing)
            cur.execute("""
                SELECT reasoning_type, COUNT(*) AS cnt
                FROM student_attempts
                WHERE reasoning_type IS NOT NULL
                GROUP BY reasoning_type
            """)
            type_counts = {r["reasoning_type"]: int(r["cnt"] or 0) for r in cur.fetchall()}

            # Recent attempts stream (bounded query, works identically on MySQL & SQLite)
            cur.execute("""
                SELECT sa.reasoning_type, sa.domain, sa.passed
                FROM student_attempts sa
                LEFT JOIN reasoning_types r ON sa.reasoning_type = r.name
                WHERE (r.active = 1 OR r.name IS NULL)
                  AND sa.reasoning_type IS NOT NULL
                  AND sa.domain IS NOT NULL
                ORDER BY sa.created_at DESC
                LIMIT 600
            """)
            recent_rows = cur.fetchall()

        # Build per-(type, domain) recent sliding window (max WINDOW_PER_PAIR items each)
        windows = defaultdict(list)
        for row in recent_rows:
            pair = (row["reasoning_type"], row["domain"])
            if len(windows[pair]) < WINDOW_PER_PAIR:
                windows[pair].append(1 if row.get("passed") else 0)

        struggling = []
        advancing = []
        for (rtype, domain), outcomes in windows.items():
            if active_types and rtype not in active_types:
                continue
            total = len(outcomes)
            if total < MIN_SAMPLES_FOR_ZONE:
                continue
            rate = sum(outcomes) / total
            entry = {
                "reasoning_type": rtype,
                "domain": domain,
                "total": total,
                "correct": sum(outcomes),
                "success_rate": round(rate, 4),
            }
            if rate < 0.80:
                struggling.append(entry)
            elif rate > 0.90:
                advancing.append(entry)

        struggling.sort(key=lambda x: x["success_rate"])
        advancing.sort(key=lambda x: (-x["success_rate"], -x["total"]))

        # Build under-sampled exploration pool (prioritize least-covered reasoning types)
        under_sampled_types = [t for t in active_types if type_counts.get(t, 0) < EXPLORATION_FLOOR]
        if not under_sampled_types and active_types:
            # Even once all types reach floor, pick from the bottom half by sample count
            sorted_types = sorted(active_types, key=lambda t: type_counts.get(t, 0))
            under_sampled_types = sorted_types[: max(3, len(sorted_types) // 2)]

        # Decide between Exploration (diversity) vs. Exploitation (homeostat zones)
        # Higher exploration when modalities are still under-sampled so no single type monopolizes
        explore_prob = 0.65 if any(type_counts.get(t, 0) < EXPLORATION_FLOOR for t in active_types) else 0.30
        roll = random.random()

        if under_sampled_types and roll < explore_prob:
            # Prefer a type different from the last cycle
            candidate_types = [t for t in under_sampled_types if last_pair is None or t != last_pair[0]]
            chosen_type = random.choice(candidate_types or under_sampled_types)
            candidate_domains = [d for d in active_domains if last_pair is None or (chosen_type, d) != last_pair]
            chosen_domain = random.choice(candidate_domains or active_domains)
            return [{
                "reasoning_type": chosen_type,
                "domain": chosen_domain,
                "selection_reason": "coverage_exploration",
            }]

        # Frustration Zone scaffolding (prefer not repeating last_pair if other struggling/explore options exist)
        if struggling:
            non_repeat_struggling = [c for c in struggling[:5] if (c["reasoning_type"], c["domain"]) != last_pair]
            if non_repeat_struggling:
                picked = random.choice(non_repeat_struggling)
                picked["selection_reason"] = "frustration_scaffolding"
                return [picked]
            # Only struggling pair was just asked — 70% chance to explore instead of hammering it back-to-back
            if under_sampled_types and random.random() < 0.70:
                chosen_type = random.choice([t for t in under_sampled_types if t != last_pair[0]] or under_sampled_types)
                chosen_domain = random.choice(active_domains)
                return [{
                    "reasoning_type": chosen_type,
                    "domain": chosen_domain,
                    "selection_reason": "anti_repeat_exploration",
                }]
            picked = struggling[0]
            picked["selection_reason"] = "frustration_scaffolding"
            return [picked]

        # Comfort Zone escalation
        if advancing:
            picked = _pick_avoiding_last(advancing[:5], last_pair)
            if picked:
                picked["selection_reason"] = "comfort_escalation"
                return [picked]

        # Balanced fallback: pick least-sampled reasoning type & varied domain
        if active_types and active_domains:
            least_type = random.choice(under_sampled_types or active_types)
            chosen_domain = random.choice(active_domains)
            return [{
                "reasoning_type": least_type,
                "domain": chosen_domain,
                "selection_reason": "balanced_rotation",
            }]

        return []
    finally:
        try:
            conn.close()
        except Exception:
            pass


def get_active_reasoning_types():
    conn = get_connection()
    try:
        with conn.cursor(dictionary=True) as cur:
            cur.execute("SELECT name, prototype FROM reasoning_types WHERE active = 1")
            return cur.fetchall()
    finally:
        try:
            conn.close()
        except Exception:
            pass


def get_active_domains():
    conn = get_connection()
    try:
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
    finally:
        try:
            conn.close()
        except Exception:
            pass
