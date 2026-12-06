import json
from db.connect import get_connection

OUTPUT_PATH = "datasets/reflection_log.jsonl"

def export_reflections_to_jsonl():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT
                cycle_id,
                agent_name,
                reasoning_type,
                domain,
                reflection,
                category,
                importance_score,
                created_at
            FROM reflection_log
            ORDER BY created_at ASC
        """)
        reflections = cur.fetchall()

    with open(OUTPUT_PATH, "w") as f:
        for row in reflections:
            entry = {
                "instruction": f"({row['agent_name']}) Reflect on {row['reasoning_type']} in domain {row['domain'] or 'general'}",
                "input": f"[cycle {row['cycle_id']}] category: {row['category']} | importance: {row['importance_score']}",
                "output": row["reflection"],
                "metadata": {
                    "reasoning_type": row["reasoning_type"],
                    "domain": row["domain"],
                    "agent": row["agent_name"],
                    "cycle_id": row["cycle_id"],
                    "created_at": row["created_at"].isoformat()
                }
            }
            f.write(json.dumps(entry) + "\n")

    print(f"[✓] Exported {len(reflections)} reflections → {OUTPUT_PATH}")
