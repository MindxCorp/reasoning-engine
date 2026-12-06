# agents/meta_agent.py

from db.connect import get_connection
import uuid
import random
import datetime
import json

def fetch_performance_summary():
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            SELECT reasoning_type, reasoning_subtype,
                   COUNT(*) AS total,
                   SUM(success) AS correct,
                   (SUM(success) / COUNT(*)) AS accuracy
            FROM task_performance
            GROUP BY reasoning_type, reasoning_subtype
            HAVING total >= 5
            ORDER BY accuracy ASC
        """)
        return cur.fetchall()

def mutate_reasoning_type(row):
    base = row["reasoning_type"]
    subtype = row.get("reasoning_subtype") or ""
    name = f"{base}_{subtype}".strip("_")

    mutations = [
        ("negate_output", "counterfactual"),
        ("goal-directed", "teleological"),
        ("map_similarity", "analogical"),
        ("compare_outcomes", "contrastive"),
        ("belief_weighting", "fuzzy_deduction"),
    ]
    mutation = random.choice(mutations)

    new_name = f"{base}_{mutation[0]}_{uuid.uuid4().hex[:6]}"
    return {
        "name": new_name,
        "base": base,
        "modifier": mutation[0],
        "alias": mutation[1],
        "score": 0.0
    }

def insert_new_reasoning_type(r):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO reasoning_types (name, description, prototype, active)
            VALUES (%s, %s, %s, TRUE)
        """, (
            r["name"],
            f"Mutated from {r['base']} using {r['modifier']}",
            json.dumps([{"base": r["base"]}, {"modifier": r["modifier"]}])
        ))

        cur.execute("""
            INSERT INTO reasoning_evolution (parent_type, mutated_name, base_type, modifier, performance_score)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            r["base"],
            r["name"],
            r["base"],
            r["modifier"],
            r["score"]
        ))

        conn.commit()
    print(f"[MetaAgent] 🧬 Created new reasoning subtype: {r['name']}")

def run_meta_agent():
    underperformers = fetch_performance_summary()
    if not underperformers:
        print("[MetaAgent] No weak types to mutate.")
        return

    for row in underperformers[:3]:  # mutate top 3 weakest
        new_r = mutate_reasoning_type(row)
        insert_new_reasoning_type(new_r)

if __name__ == "__main__":
    run_meta_agent()
