import os
from db.connect import get_connection
from datetime import datetime

def register_generator_in_db(name, path):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO generators (name, path, registered)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE path = VALUES(path), registered = TRUE
        """, (name, path, True))
        conn.commit()


def create_hybrid_generator(reasoning_type, path):
    parts = reasoning_type.split("-")
    description = f"A hybrid reasoning task combining: {', '.join(parts)}"
    template = f"""
def generate_{reasoning_type.replace('-', '_')}_task(domain):
    return {{
        "program": "def f(x): return x",
        "input": 1,
        "expected_output": 1,
        "examples": [{{"input": 1, "output": 1}}],
        "description": "{description} in {{domain}}.",
        "reasoning_type": "{reasoning_type}",
        "reasoning_subtype": "hybrid",
        "domain": domain
    }}
"""
    with open(path, "w") as f:
        f.write(template.strip())
    print(f"[GeneratorBuilder] ✅ Created: {path}")


def update_generator_builder(reasoning_type, path):
    conn = get_connection()
    with conn.cursor(dictionary=True) as cur:
        cur.execute("""
            INSERT INTO generators (name, path, registered, created_at)
            VALUES (%s, %s, 1, %s)
            ON DUPLICATE KEY UPDATE path=VALUES(path), registered=1
        """, (reasoning_type, path, datetime.utcnow()))
        conn.commit()
    print(f"[GeneratorBuilder] 🧠 Registered generator in DB: {reasoning_type}")

