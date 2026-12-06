# trace_replay.py

import sys
from db.connect import get_connection

def replay_trace(cycle_id):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT agent_name, phase, message, created_at
            FROM agent_trace_log
            WHERE cycle_id = %s
            ORDER BY created_at ASC, id ASC
        """, (cycle_id,))
        traces = cur.fetchall()

    if not traces:
        print(f"No trace found for cycle ID: {cycle_id}")
        return

    print(f"\n📜 Replaying trace for cycle: {cycle_id}\n{'='*60}")

    for trace in traces:
        agent = trace["agent_name"]
        phase = trace["phase"]
        msg = trace["message"]
        ts = trace["created_at"].strftime("%Y-%m-%d %H:%M:%S")

        print(f"[{ts} | {agent} | {phase}]\n{msg}\n{'-'*60}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python trace_replay.py <cycle_id>")
    else:
        replay_trace(sys.argv[1])
