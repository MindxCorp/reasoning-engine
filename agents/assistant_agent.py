# agents/assistant_agent.py
import datetime
from uuid import uuid4
from db.connect import get_connection
from llm.mind_interface import query_llm
from tools.tool_loader import fetch_tool
import os

TOOL_DIR = "tools"

def fetch_pending_tasks():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SELECT * FROM agent_tasks WHERE status = 'pending'")
        return cur.fetchall()

def update_task_status(task_id, status):
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("UPDATE agent_tasks SET status = %s WHERE id = %s", (status, task_id))
        conn.commit()

def fulfill_task(task):
    print(f"[AssistantAgent] Working on: {task['description']}")
    prompt = f"""
You are an autonomous AI engineer.

Task:
{task['description']}

Generate or improve Python code for the tool: {task['target_tool']}.
Respond using a code block like: ```python ... ```
"""

    response = query_llm(role="assistant", task={"prompt_override": prompt})
    code = extract_code_block(response["raw"])

    if code:
        tool_path = os.path.join(TOOL_DIR, f"{task['target_tool']}.py")
        with open(tool_path, "w") as f:
            f.write(code)
        print(f"[AssistantAgent] ✅ Wrote: {tool_path}")
        update_task_status(task["id"], "complete")
    else:
        print(f"[AssistantAgent] ❌ No valid code extracted.")
        update_task_status(task["id"], "error")

def extract_code_block(text):
    if "```python" in text:
        return text.split("```python")[1].split("```")[0].strip()
    return None

def run_assistant_cycle():
    tasks = fetch_pending_tasks()
    for task in tasks:
        fulfill_task(task)

if __name__ == "__main__":
    run_assistant_cycle()
