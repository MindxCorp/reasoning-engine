# datasets/distill_from_db.py

import json
import os
from db.connect import get_connection

OUTPUT_PATH = "datasets/reasoning_dataset.jsonl"
os.makedirs("datasets", exist_ok=True)

def fetch_distillable_cycles():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT program, input, expected_output, student_answer, reasoning_path, reasoning_type
            FROM cycle_log
            WHERE JSON_EXTRACT(evaluation, '$.correct') = true
        """)
        return cur.fetchall()

def build_prompt_completion(row):
    reasoning_type = row["reasoning_type"]
    program = row["program"]
    input_val = row["input"]
    output_val = row["expected_output"]
    answer = row["student_answer"]
    steps = json.loads(row["reasoning_path"]) if isinstance(row["reasoning_path"], str) else row["reasoning_path"]
    reasoning_text = "\n".join(steps)

    if reasoning_type == "deduction":
        prompt = f"""You are a deduction engine.

Program:
{program}

Input: {input_val}

Step through the logic and determine the correct output.
### Reasoning:
{reasoning_text}"""

    elif reasoning_type == "abduction":
        prompt = f"""You are an abduction engine.

Program:
{program}

Observed Output: {output_val}

Infer the most likely input that caused it.
### Reasoning:
{reasoning_text}"""

    elif reasoning_type == "induction":
        prompt = f"""You are an induction engine.

Observed Program:
{program}

Given prior observations, explain what the program does.
### Reasoning:
{reasoning_text}"""

    else:
        prompt = f"""You are a general reasoning engine.

Program:
{program}

Input: {input_val}

Explain the result.
### Reasoning:
{reasoning_text}"""

    return {
        "prompt": prompt,
        "completion": f"Final Answer: {answer}"
    }

def run_distillation():
    examples = fetch_distillable_cycles()
    total = 0

    with open(OUTPUT_PATH, "w") as f:
        for row in examples:
            item = build_prompt_completion(row)
            f.write(json.dumps(item) + "\n")
            total += 1

    print(f"[Distill] ✅ Wrote {total} examples to {OUTPUT_PATH}")

if __name__ == "__main__":
    run_distillation()
