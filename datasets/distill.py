# datasets/distill.py
import json
import os

LOG_FILE = "logs/cycle_log.jsonl"
OUTPUT_FILE = "datasets/reasoning_dataset.jsonl"

os.makedirs("datasets", exist_ok=True)

def clean_reasoning_entry(log_entry):
    reasoning_type = log_entry["reasoning_type"]
    program = log_entry["program"]
    domain = log_entry.get("domain", "general")
    reasoning_path = "\n".join(log_entry["reasoning_path"])
    answer = log_entry["student_answer"]

    if reasoning_type == "deduction":
        prompt = f"""You are a deduction engine.

Given this function:
{program}

Input: {log_entry['input']}

Step through your reasoning to determine the correct output.
"""
        return {
            "prompt": prompt + "\n### Reasoning:\n" + reasoning_path,
            "completion": f"Final Answer: {answer}"
        }

    elif reasoning_type == "abduction":
        prompt = f"""You are an abduction engine.

Given this function:
{program}

Observed Output: {log_entry['expected_output']}

Infer the possible input that caused this.
"""
        return {
            "prompt": prompt + "\n### Reasoning:\n" + reasoning_path,
            "completion": f"Final Answer: {answer}"
        }

    elif reasoning_type == "induction":
        examples = log_entry.get("examples", [])
        lines = "\n".join([f"{ex['i']} -> {ex['o']}" for ex in examples])
        prompt = f"""You are an induction engine.

Given the following input-output examples:
{lines}

Infer the function or pattern that connects them.
"""
        return {
            "prompt": prompt + "\n### Reasoning:\n" + reasoning_path,
            "completion": f"Final Answer: {answer}"
        }

    return None

def distill_dataset():
    print("[Distill] Starting dataset distillation...")
    count = 0
    with open(LOG_FILE, "r") as lf, open(OUTPUT_FILE, "w") as outf:
        for line in lf:
            try:
                entry = json.loads(line)
                if not entry["evaluation"]["correct"]:
                    continue  # optionally skip incorrect answers

                formatted = clean_reasoning_entry(entry)
                if formatted:
                    outf.write(json.dumps(formatted) + "\n")
                    count += 1
            except Exception as e:
                print(f"[Distill] Error processing line: {e}")

    print(f"[Distill] Completed. {count} examples written to {OUTPUT_FILE} ✅")

if __name__ == "__main__":
    distill_dataset()
