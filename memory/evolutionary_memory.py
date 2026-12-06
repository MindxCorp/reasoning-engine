# memory/evolutionary_memory.py
"""
Active In-Context Evolutionary Memory Bank.
Indexes verified, high-quality reasoning traces and feeds them recursively back
into the Student Agent's in-context prompt exemplars.
As the engine solves higher-complexity problems, the exemplars automatically evolve.
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from db.connect import get_connection

MEMORY_FILE = Path(__file__).resolve().parent / "evolutionary_exemplars.json"


def rebuild_evolutionary_memory(limit_per_type: int = 5) -> Dict[str, Any]:
    """
    Scans the distillation_dataset and task_queue for verified passing traces,
    ranking them by complexity_score and freshness.
    """
    conn = get_connection()
    memory_store: Dict[str, List[Dict[str, Any]]] = {}

    with conn.cursor(dictionary=True) as cur:
        query = """
        SELECT
            d.task_id,
            d.reasoning_type,
            d.domain,
            d.complexity_score,
            d.student_attempt,
            d.reasoning_path,
            t.input,
            t.expected_output
        FROM distillation_dataset d
        JOIN task_queue t ON t.task_id = d.task_id
        WHERE d.test_result = 'pass'
        ORDER BY d.complexity_score DESC, d.created_at DESC
        """
        cur.execute(query)
        rows = cur.fetchall() or []

    for r in rows:
        rtype = r.get("reasoning_type", "general")
        domain = r.get("domain", "general")
        key = f"{rtype}::{domain}"

        if key not in memory_store:
            memory_store[key] = []

        if len(memory_store[key]) < limit_per_type:
            raw_input = r.get("input")
            parsed_input = raw_input
            if isinstance(raw_input, str):
                try:
                    parsed_input = json.loads(raw_input)
                except Exception:
                    pass

            exemplar = {
                "task_id": r.get("task_id"),
                "reasoning_type": rtype,
                "domain": domain,
                "complexity_score": float(r.get("complexity_score") or 1.0),
                "input": parsed_input,
                "expected_output": r.get("expected_output"),
                "student_answer": r.get("student_attempt"),
                "reasoning_path": r.get("reasoning_path")
            }
            memory_store[key].append(exemplar)

    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory_store, f, indent=2)

    total_exemplars = sum(len(v) for v in memory_store.values())
    print(f"[EvolutionaryMemory] 🧠 Rebuilt memory bank: {total_exemplars} gold exemplars across {len(memory_store)} categories.")
    return memory_store


def get_evolved_exemplars(reasoning_type: str, domain: str = "general", max_count: int = 2) -> List[Dict[str, Any]]:
    """
    Retrieves the latest evolved high-complexity exemplars for a given reasoning type and domain.
    """
    if not MEMORY_FILE.exists():
        rebuild_evolutionary_memory()

    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            memory_store = json.load(f)
    except Exception:
        return []

    # 1. Look for exact type and domain match
    key = f"{reasoning_type}::{domain}"
    if key in memory_store and memory_store[key]:
        return memory_store[key][:max_count]

    # 2. Look for any domain with the same reasoning type
    fallback_pool = []
    for k, v in memory_store.items():
        if k.startswith(f"{reasoning_type}::"):
            fallback_pool.extend(v)

    if fallback_pool:
        # Sort by highest complexity
        fallback_pool.sort(key=lambda x: x.get("complexity_score", 0), reverse=True)
        return fallback_pool[:max_count]

    return []


if __name__ == "__main__":
    rebuild_evolutionary_memory()
