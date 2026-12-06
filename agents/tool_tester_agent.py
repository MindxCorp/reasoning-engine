# agents/tool_tester_agent.py
from tools.tool_loader import fetch_tool, call_tool_by_name
from db.connect import get_connection
import json
import datetime
import os

LOG_DIR = "logs/tool_tests"
os.makedirs(LOG_DIR, exist_ok=True)

def run_tool_tests():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT * FROM tool_registry WHERE active = 1")
        tools = cur.fetchall()

    log_entries = []

    for tool in tools:
        name = tool["name"]
        input_format = tool["input_format"]
        print(f"\n[TestAgent] Running tool: {name}...")

        # Example input map (add more coverage later)
        example_inputs = {
            "triplet": {
                "reasoning_type": "deduction",
                "p": "def f(x): return x + 1",
                "i": "4",
                "o": "5"
            },
            "causal_query": {
                "entity": "rain",
                "question": "effects"
            },
            "goal+constraints": {
                "goal": "have_tea",
                "facts": ["fetch_teabag"]
            }
        }

        input_args = example_inputs.get(input_format, {})
        try:
            result = call_tool_by_name(name, **input_args)
            log_entry = {
                "tool_name": name,
                "input": input_args,
                "output": result,
                "timestamp": datetime.datetime.utcnow().isoformat()
            }
            log_entries.append(log_entry)
            print(f"[Tool OK] {name} ✅")
        except Exception as e:
            print(f"[Tool FAIL] {name} ❌ {e}")
            log_entries.append({
                "tool_name": name,
                "input": input_args,
                "error": str(e),
                "timestamp": datetime.datetime.utcnow().isoformat()
            })

    log_file = os.path.join(LOG_DIR, f"tool_run_{datetime.datetime.utcnow().isoformat()}.json")
    with open(log_file, "w") as f:
        json.dump(log_entries, f, indent=2)

    print(f"\n[ToolTester] Finished testing {len(tools)} tools. Results written to: {log_file}")
