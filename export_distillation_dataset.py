# export_distillation_dataset.py
"""
Distillation Exporter for LLM Training and Model Evolution.
Converts verified traces in distillation_dataset into:
1. datasets/fine_tune_cot.jsonl (Standard Chat format for SFT / LoRA / OpenAI)
2. datasets/contrastive_distillation.jsonl (Error -> Hint -> Self-Correction pairs)
3. datasets/distillation_dataset.jsonl (Raw comprehensive trace logs)
"""

import json
import os
from pathlib import Path
from db.connect import get_connection
from typing import Dict, Any, List

DATASET_DIR = Path(__file__).resolve().parent / "datasets"
DATASET_DIR.mkdir(exist_ok=True)

RAW_EXPORT_PATH = DATASET_DIR / "distillation_dataset.jsonl"
COT_EXPORT_PATH = DATASET_DIR / "fine_tune_cot.jsonl"
CONTRASTIVE_EXPORT_PATH = DATASET_DIR / "contrastive_distillation.jsonl"


def fetch_all_distilled_records() -> List[Dict[str, Any]]:
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT
                d.task_id,
                d.cycle_id,
                d.reasoning_type,
                d.domain,
                d.complexity_score,
                d.student_attempt,
                d.reasoning_path,
                d.attempt_number,
                d.test_result,
                d.hint_given,
                d.final_outcome,
                d.reflection,
                t.program,
                t.input,
                t.expected_output
            FROM distillation_dataset d
            LEFT JOIN task_queue t ON t.task_id = d.task_id
            ORDER BY d.created_at ASC
        """)
        return cur.fetchall() or []


def build_chat_format(row: Dict[str, Any]) -> Dict[str, Any]:
    """Formats a passing trace into standard instruction-tuning format."""
    reasoning_type = row.get("reasoning_type", "general")
    domain = row.get("domain", "general")
    raw_input = row.get("input")

    input_text = ""
    if isinstance(raw_input, str):
        try:
            parsed = json.loads(raw_input)
            if isinstance(parsed, dict) and "premises" in parsed:
                premise_str = "\n".join(f"- {p}" for p in parsed.get("premises", []))
                input_text = f"Premises:\n{premise_str}\n\nCandidate Conclusion: {parsed.get('conclusion', '')}"
            else:
                input_text = str(raw_input)
        except Exception:
            input_text = raw_input
    elif isinstance(raw_input, dict):
        input_text = json.dumps(raw_input, indent=2)

    prompt = f"Domain: {domain}\nReasoning Type: {reasoning_type}\n\n{input_text}\n\nEvaluate the logic step-by-step and conclude with Answer: <final answer>"

    raw_path = row.get("reasoning_path")
    if isinstance(raw_path, str):
        reasoning_str = raw_path
    elif isinstance(raw_path, list):
        reasoning_str = "\n".join(raw_path)
    else:
        reasoning_str = ""

    completion = f"{reasoning_str}\n\nAnswer: {row.get('student_attempt')}"

    return {
        "messages": [
            {
                "role": "system",
                "content": f"You are a rigorous, formal reasoning engine specialized in {reasoning_type} across multiple domains."
            },
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": completion.strip()}
        ],
        "metadata": {
            "task_id": row.get("task_id"),
            "reasoning_type": reasoning_type,
            "domain": domain,
            "complexity_score": row.get("complexity_score"),
            "attempt_number": row.get("attempt_number"),
            "student_provider": os.getenv("LLM_PROVIDER", "ollama"),
            "student_model": os.getenv("LLM_MODEL", "deepseek-r1:14b"),
            "training_provider": os.getenv("TRAINING_LLM_PROVIDER", "ollama"),
            "training_model": os.getenv("TRAINING_LLM_MODEL", "deepseek-r1:14b"),
            "training_profile": os.getenv("TRAINING_LLM_PROFILE", "reasoning"),
        }
    }


def export_all_datasets() -> Dict[str, int]:
    raw_records = fetch_all_distilled_records()
    if not raw_records:
        print("[DistillExporter] ℹ️ No records found in distillation_dataset.")
        return {"raw": 0, "cot": 0, "contrastive": 0}

    # Deduplicate strictly by (task_id, attempt_number) so exported JSONLs stay clean
    dedup_map: Dict[tuple, Dict[str, Any]] = {}
    for r in raw_records:
        key = (r.get("task_id"), int(r.get("attempt_number") or 1))
        if key not in dedup_map:
            dedup_map[key] = r
    records = list(dedup_map.values())

    raw_count = 0
    cot_count = 0
    contrastive_count = 0

    # Group by task_id to find multi-attempt self-corrections
    by_task: Dict[str, List[Dict[str, Any]]] = {}
    for r in records:
        tid = r.get("task_id")
        by_task.setdefault(tid, []).append(r)

    # 1. Export Raw Dataset
    with open(RAW_EXPORT_PATH, "w", encoding="utf-8") as rf:
        for r in records:
            clean_r = {k: float(v) if k == "complexity_score" and v is not None else v for k, v in r.items()}
            rf.write(json.dumps(clean_r) + "\n")
            raw_count += 1

    # 2. Export Verified CoT (Only unique passing attempts)
    seen_cot = set()
    with open(COT_EXPORT_PATH, "w", encoding="utf-8") as cot_f:
        for r in records:
            if r.get("test_result") == "pass":
                chat_item = build_chat_format(r)
                msgs = chat_item.get("messages", [])
                sig = (
                    msgs[1]["content"] if len(msgs) > 1 else "",
                    msgs[2]["content"] if len(msgs) > 2 else "",
                )
                if sig in seen_cot:
                    continue
                seen_cot.add(sig)
                cot_f.write(json.dumps(chat_item) + "\n")
                cot_count += 1

    # 3. Export Contrastive Pairs (Fail -> Hint -> Pass)
    with open(CONTRASTIVE_EXPORT_PATH, "w", encoding="utf-8") as c_f:
        for tid, attempts in by_task.items():
            if len(attempts) > 1:
                fail_att = next((a for a in attempts if a.get("test_result") == "fail"), None)
                pass_att = next((a for a in attempts if a.get("test_result") == "pass"), None)
                if fail_att and pass_att:
                    pair = {
                        "task_id": tid,
                        "reasoning_type": pass_att.get("reasoning_type"),
                        "domain": pass_att.get("domain"),
                        "initial_error": fail_att.get("student_attempt"),
                        "hint_received": fail_att.get("hint_given"),
                        "reflection": fail_att.get("reflection"),
                        "corrected_reasoning": pass_att.get("reasoning_path"),
                        "final_correct_answer": pass_att.get("student_attempt")
                    }
                    c_f.write(json.dumps(pair) + "\n")
                    contrastive_count += 1

    print(f"[DistillExporter] ✅ Export complete:")
    print(f"   • Raw Traces: {raw_count} -> {RAW_EXPORT_PATH}")
    print(f"   • Verified CoT Traces: {cot_count} -> {COT_EXPORT_PATH}")
    print(f"   • Contrastive Pairs: {contrastive_count} -> {CONTRASTIVE_EXPORT_PATH}")

    return {"raw": raw_count, "cot": cot_count, "contrastive": contrastive_count}


if __name__ == "__main__":
    export_all_datasets()
